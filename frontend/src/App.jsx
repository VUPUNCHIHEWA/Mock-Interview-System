import { useState, useCallback } from "react";
import { BrowserRouter, Routes, Route, Link } from "react-router-dom";
import { Menu, Video, LayoutDashboard } from "lucide-react";
import { APP_NAME } from "./config/Brand";

import Landing from "./pages/Landing";
import Login from "./pages/Login";
import Signup from "./pages/Signup";
import Consent from "./pages/Consent";
import Dashboard from "./pages/Dashboard";
import Sidebar from './components/Sidebar';

import History from "./pages/History";
import CV from "./pages/CV";
import VerifyOTP from "./pages/VerifyOTP";
import InterviewSetup from './pages/InterviewSetup';
import InterviewSession from './pages/InterviewSession';
import InterviewResults from './pages/InterviewResults';
import Profile from './pages/Profile';
import ProgressPage from './pages/ProgressPage';
import CustomPractice from './pages/Custompractice';
import PracticeHistory from './pages/Practicehistory';

// The desktop sidebar can be collapsed to icons; the choice is remembered in
// this browser (ASSUMPTIONS I29). Storage can be blocked (private window),
// so every read/write is wrapped in try/catch and the default is "open".
const SIDEBAR_KEY = "sidebarCollapsed";
const readCollapsed = () => {
  try {
    return localStorage.getItem(SIDEBAR_KEY) === "true";
  } catch {
    return false;
  }
};

// Layout for pages inside the app: sidebar on the left (desktop), or a top
// bar with a menu button that opens the sidebar as a drawer (phone).
const MainLayout = ({ children }) => {
  const [menuOpen, setMenuOpen] = useState(false);
  const closeMenu = useCallback(() => setMenuOpen(false), []);
  const [collapsed, setCollapsed] = useState(readCollapsed);
  const toggleCollapsed = useCallback(() => {
    setCollapsed((c) => {
      try {
        localStorage.setItem(SIDEBAR_KEY, String(!c));
      } catch {
        // not saved - the sidebar still works for this visit
      }
      return !c;
    });
  }, []);

  return (
    <div className="flex min-h-screen bg-slate-50 text-slate-900">
      <Sidebar mobileOpen={menuOpen} onClose={closeMenu} collapsed={collapsed} onToggleCollapse={toggleCollapsed} />
      <div className="flex min-w-0 flex-1 flex-col">
        {/* Phone top bar */}
        <header className="sticky top-0 z-30 flex h-14 items-center justify-between border-b border-slate-200 bg-white px-4 md:hidden">
          <Link to="/dashboard" className="flex items-center gap-2">
            <span className="grid h-7 w-7 place-items-center rounded-md bg-blue-600 text-white">
              <Video size={15} strokeWidth={2.2} />
            </span>
            <span className="font-semibold">{APP_NAME}</span>
          </Link>
          <button
            type="button"
            onClick={() => setMenuOpen(true)}
            className="rounded-lg p-2 text-slate-700 hover:bg-slate-100"
            aria-label="Open menu"
          >
            <Menu size={22} />
          </button>
        </header>
        <main className="flex-1 px-4 py-6 md:px-8 md:py-8 lg:px-10">
          <div className="mx-auto max-w-6xl">{children}</div>
        </main>
      </div>
    </div>
  );
};

// Focus layout (ASSUMPTIONS I30): no sidebar, only a slim top bar with the
// logo and a Dashboard link. Used where the student should concentrate:
// the camera & microphone check before an interview and the Results report.
const FocusLayout = ({ children }) => (
  <div className="min-h-screen bg-slate-50 text-slate-900">
    <header className="sticky top-0 z-30 border-b border-slate-200 bg-white">
      <div className="mx-auto flex h-14 max-w-6xl items-center justify-between px-4 md:px-8 lg:px-10">
        <Link to="/dashboard" className="flex items-center gap-2">
          <span className="grid h-7 w-7 place-items-center rounded-md bg-blue-600 text-white">
            <Video size={15} strokeWidth={2.2} />
          </span>
          <span className="font-semibold">{APP_NAME}</span>
        </Link>
        <Link
          to="/dashboard"
          className="inline-flex items-center gap-1.5 rounded-lg px-3 py-2 text-sm text-slate-600 transition-colors hover:bg-slate-100 hover:text-slate-900"
        >
          <LayoutDashboard size={16} />
          Dashboard
        </Link>
      </div>
    </header>
    <main className="px-4 py-6 md:px-8 md:py-8 lg:px-10">
      <div className="mx-auto max-w-6xl">{children}</div>
    </main>
  </div>
);

function App() {
  return (
    <BrowserRouter>
      <Routes>

        <Route path="/" element={<Landing />} />
        <Route path="/login" element={<Login />} />
        <Route path="/signup" element={<Signup />} />
        <Route path="/consent" element={<Consent />} />
        <Route path="/verify-otp" element={<VerifyOTP />} />


        <Route path="/dashboard" element={<MainLayout><Dashboard /></MainLayout>} />
        <Route path="/InterviewSetup" element={<FocusLayout><InterviewSetup /></FocusLayout>} />
        <Route path="/history" element={<MainLayout><History /></MainLayout>} />
        <Route path="/cv" element={<MainLayout><CV /></MainLayout>} />
        <Route path="/profile" element={<MainLayout><Profile /></MainLayout>} />

        <Route path="/interview-session" element={<InterviewSession />} />
        <Route path="/interview-results" element={<FocusLayout><InterviewResults /></FocusLayout>} />
        <Route path="/progress" element={<MainLayout><ProgressPage /></MainLayout>} />
        {/* Supporting feature: practise with your own questions (not tracked) */}
        <Route path="/custom-practice" element={<MainLayout><CustomPractice /></MainLayout>} />
        <Route path="/practice-history" element={<MainLayout><PracticeHistory /></MainLayout>} />

      </Routes>
    </BrowserRouter>
  );
}

export default App;