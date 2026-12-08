// ---------------------------------------------------------------------------
// Form checks shared by the Profile and CV builder pages
// (form validation review, 30 Nov 2026 - ASSUMPTIONS J1-J6).
// The SAME rules are checked again in backend/app/schemas.py, so keep the
// two files in step if a limit changes.
// ---------------------------------------------------------------------------

export const LIMITS = {
  name: 100,
  email: 254,
  shortText: 255,
  longText: 3000,
  github: 39,
  phone: 20,
};

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
const PHONE_RE = /^\+?[0-9 ()-]{7,20}$/;
const GITHUB_RE = /^[A-Za-z0-9](?:[A-Za-z0-9]|-(?=[A-Za-z0-9])){0,38}$/;
const LINKEDIN_RE = /^(https?:\/\/)?([a-z0-9-]+\.)*linkedin\.com\/\S*$/i;

const clean = (v) => (v || "").trim();

export const checkEmail = (v, required = false) => {
  const s = clean(v);
  if (!s) return required ? "Please enter an email address." : "";
  if (s.length > LIMITS.email || !EMAIL_RE.test(s)) return "Please enter a valid email address, e.g. you@example.com";
  return "";
};

export const checkPhone = (v) => {
  const s = clean(v);
  if (!s) return "";
  return PHONE_RE.test(s) ? "" : "Please enter a valid phone number (7-20 digits; +, spaces, brackets and hyphens allowed).";
};

export const checkGithub = (v) => {
  const s = clean(v);
  if (!s) return "";
  return GITHUB_RE.test(s) ? "" : "Use letters, numbers and single hyphens only (up to 39 characters).";
};

export const checkLinkedIn = (v) => {
  const s = clean(v);
  if (!s) return "";
  if (s.length > LIMITS.shortText) return `Must be ${LIMITS.shortText} characters or fewer.`;
  return LINKEDIN_RE.test(s) ? "" : "Please enter a LinkedIn profile link, e.g. https://linkedin.com/in/your-name";
};

export const checkLength = (v, limit, label, required = false) => {
  const s = clean(v);
  if (!s && required) return `Please enter ${label.toLowerCase()}.`;
  if (s.length > limit) return `${label} must be ${limit} characters or fewer.`;
  return "";
};

/** Keeps only the fields that have an error message. */
export const onlyErrors = (errors) =>
  Object.fromEntries(Object.entries(errors).filter(([, msg]) => !!msg));

/** Turns a backend error into one readable sentence. */
export const apiError = (err, fallback) => {
  const detail = err?.response?.data?.detail;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail) && detail[0]?.msg) return String(detail[0].msg).replace(/^Value error,\s*/i, "");
  if (!err?.response) return "Cannot reach the server. Please check that the backend is running.";
  return fallback;
};