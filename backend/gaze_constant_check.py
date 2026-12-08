"""
Gaze constant check for ConfiLens (Columbia Gaze Data Set)
==========================================================
Runs the system's own eye contact method (backend/app/services/visual_analysis.py)
on Columbia Gaze Data Set images and reports:
  1. the gaze error for degrees-per-iris-unit values from 150 to 280
     (with the personal baseline, as in the system),
  2. a leave-one-person-out test (fit on the other people, test on one),
  3. the value found from the "looking at the camera" images only,
  4. eye contact scores by gaze angle and by head angle,
  5. the up-down (vertical) result.

Usage (from the project root, with the backend's Python environment):
    python gaze_constant_check.py --data path/to/columbia_folders --backend backend
The data folder must contain one sub-folder per person (0001, 0002, ...)
with images named like 0001_2m_-15P_0V_10H.jpg.
Outputs: gaze_check_raw.csv (one row per image) and a printed summary.
"""
import argparse, csv, glob, math, os, re, sys

import cv2
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument("--data", required=True, help="folder with the person sub-folders")
ap.add_argument("--backend", default="backend", help="path to the backend folder")
ap.add_argument("--width", type=int, default=1280, help="resize width (webcam-like)")
ap.add_argument("--out", default="gaze_check_raw.csv")
args = ap.parse_args()

sys.path.insert(0, args.backend)
import mediapipe as mp
from app.services import visual_analysis as va   # the system's own code

if not va.MP_AVAILABLE:
    sys.exit("MediaPipe FaceLandmarker could not start.")

# ---------------------------------------------------------------- 1. measure
rows = []
files = sorted(glob.glob(os.path.join(args.data, "*", "*.jpg")))
for i, f in enumerate(files, 1):
    m = re.search(r"(\d+)_2m_(-?\d+)P_(-?\d+)V_(-?\d+)H", os.path.basename(f))
    if not m:
        continue
    pid, P, V, H = m.group(1), int(m.group(2)), int(m.group(3)), int(m.group(4))
    img = cv2.imread(f)
    s = args.width / img.shape[1]
    img = cv2.resize(img, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    h, w, _ = img.shape
    res = va._face_landmarker.detect(
        mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(img, cv2.COLOR_BGR2RGB)))
    if not res.face_landmarks or not res.facial_transformation_matrixes:
        print("no face:", f)
        continue
    L = res.face_landmarks[0]
    yaw, pitch, roll = va.head_angles_from_matrix(res.facial_transformation_matrixes[0])
    lh, lv = va._iris_offset(L, 468, 33, 133, w, h)
    rh, rv = va._iris_offset(L, 473, 362, 263, w, h)
    rows.append(dict(pid=pid, P=P, V=V, H=H, yaw=yaw, pitch=pitch, roll=roll,
                     iris_h=(lh + rh) / 2, iris_v=(lv + rv) / 2))
    if i % 50 == 0:
        print(f"{i}/{len(files)} images done")

with open(args.out, "w", newline="") as fh:
    wr = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
    wr.writeheader(); wr.writerows(rows)

people = sorted({r["pid"] for r in rows})
# personal baseline = the image looking at the camera with the head straight
base = {r["pid"]: r for r in rows if r["P"] == 0 and r["V"] == 0 and r["H"] == 0}


def gaze_lr(r, k):
    """left-right gaze after removing the personal baseline (as in the system)"""
    b = base[r["pid"]]
    g = r["yaw"] + k * r["iris_h"]
    gb = b["yaw"] + k * b["iris_h"]
    return g - max(-15, min(15, gb))


def gaze_ud(r):
    b = base[r["pid"]]
    n = va.GAZE_NEUTRAL_IRIS_V
    g = r["pitch"] + va.GAZE_DEG_PER_IRIS_UNIT * (r["iris_v"] - n)
    gb = b["pitch"] + va.GAZE_DEG_PER_IRIS_UNIT * (b["iris_v"] - n)
    return g - max(-15, min(15, gb))


def mae(sub, k):
    return float(np.mean([abs(gaze_lr(r, k) - r["H"]) for r in sub]))


ks = range(150, 281)
print("\n=== Images:", len(rows), "| people:", ", ".join(people))

# ---------------------------------------------------------------- 2. value search
best = min(ks, key=lambda k: mae(rows, k))
print("\n1) Left-right gaze error by value (personal baseline used, as in the system)")
for k in (150, 180, 200, 210, 213, 216, 220, 250):
    print(f"   k = {k}: mean error {mae(rows, k):.3f} deg")
print(f"   Lowest error at k = {best} ({mae(rows, best):.3f} deg)")
r_ = np.corrcoef([gaze_lr(r, 213) for r in rows], [r["H"] for r in rows])[0, 1]
print(f"   Agreement with the true angle (k = 213): r = {r_:.2f}")

# ---------------------------------------------------------------- 3. leave-one-person-out
print("\n2) Fit on the other people, test on one person")
for p in people:
    tr = [r for r in rows if r["pid"] != p]
    te = [r for r in rows if r["pid"] == p]
    k = min(ks, key=lambda k: mae(tr, k))
    print(f"   person {p}: fitted k = {k}, error {mae(te, k):.2f} deg (with 213: {mae(te, 213):.2f} deg)")

# ---------------------------------------------------------------- 4. camera-only images
cam = [r for r in rows if r["H"] == 0 and r["V"] == 0]
kc = min(ks, key=lambda k: mae(cam, k))
sd_head = np.std([r["yaw"] for r in cam], ddof=1)
sd_gaze = np.std([r["yaw"] + 213 * r["iris_h"] for r in cam], ddof=1)
print(f"\n3) Only images looking at the camera (n = {len(cam)}): lowest error at k = {kc}")
print(f"   spread of angle: head only {sd_head:.1f} deg -> head + 213 x iris {sd_gaze:.1f} deg")

# ---------------------------------------------------------------- 5. eye contact scores
def score(r):
    return va.eye_contact_score(gaze_lr(r, va.GAZE_DEG_PER_IRIS_UNIT), gaze_ud(r), None)[0]

print("\n4) Eye contact score by left-right gaze angle (up-down 0)")
for a in (0, 5, 10, 15):
    sub = [r for r in rows if r["V"] == 0 and abs(r["H"]) == a]
    sc = [score(r) for r in sub]
    er = [abs(gaze_lr(r, 213) - r["H"]) for r in sub]
    print(f"   {a:>2} deg: n = {len(sub)}, mean error {np.mean(er):.1f} deg, "
          f"mean score {np.mean(sc):.1f}, full score {100*np.mean([s == 100 for s in sc]):.0f} %")
print("   Looking at the camera, by head angle:")
for P in (-30, -15, 0, 15, 30):
    sub = [r for r in rows if r["H"] == 0 and r["V"] == 0 and r["P"] == P]
    print(f"   head {P:>3} deg: mean score {np.mean([score(r) for r in sub]):.1f}")

# ---------------------------------------------------------------- 6. vertical
t = np.array([-r["V"] for r in rows])               # down = positive, as in the system
g = np.array([gaze_ud(r) for r in rows])
slope = np.polyfit(t, g, 1)[0]
print(f"\n5) Up-down: slope {slope:.2f}, r = {np.corrcoef(t, g)[0, 1]:.2f}")
print(f"   Resting iris height at up-down 0: {np.mean([r['iris_v'] for r in rows if r['V'] == 0]):.3f} "
      f"(value used {va.GAZE_NEUTRAL_IRIS_V})")
print(f"\nRaw values saved to {args.out}")