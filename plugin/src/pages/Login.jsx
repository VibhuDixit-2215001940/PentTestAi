import { useEffect, useRef, useState } from "react";
import { useAuth } from "../contexts/AuthContext";
import { useNavigate, Link } from "react-router-dom";
import toast from "react-hot-toast";
import { HiOutlineEye } from "react-icons/hi2";
import Logo from "../assets/PentestAI.svg";
import GridScan from "../components/GridScan";
import SoftCardWaves from "../components/SoftCardWaves";
import "./Login.css";

const DOOR_MS = 3800;
const DOOR_MS_REDUCED = 400;

const Login = () => {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [opening, setOpening] = useState(false);
  const [RevealUI, setRevealUI] = useState(null);
  const animatingRef = useRef(false);
  const { login, loginDemo } = useAuth();
  const navigate = useNavigate();

  useEffect(() => {
    return () => {
      animatingRef.current = false;
    };
  }, []);

  const prefersReducedMotion = () =>
    typeof window !== "undefined" &&
    window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;

  const enterWithDoors = async (authFn) => {
    if (animatingRef.current || opening || loading) return;

    setLoading(true);
    try {
      const response = await authFn();
      toast.success(response.message || "Welcome back");

      animatingRef.current = true;
      setLoading(false);

      const [{ default: AppShell }, { default: Dashboard }] = await Promise.all([
        import("../components/AppShell"),
        import("../section/Dashboard"),
      ]);
      setRevealUI({ AppShell, Dashboard });
      requestAnimationFrame(() => {
        requestAnimationFrame(() => setOpening(true));
      });

      const delay = prefersReducedMotion() ? DOOR_MS_REDUCED : DOOR_MS;
      window.setTimeout(() => {
        navigate("/panel/dashboard", { replace: true });
      }, delay);
    } catch (error) {
      toast.error(error.message || "Unable to sign in");
      setLoading(false);
      animatingRef.current = false;
      setOpening(false);
      setRevealUI(null);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!email || !password) {
      toast.error("Email and password are required");
      return;
    }
    await enterWithDoors(() => login(email, password));
  };

  const handleDemo = async () => {
    await enterWithDoors(() => loginDemo());
  };

  const Shell = RevealUI?.AppShell;
  const Dash = RevealUI?.Dashboard;
  const busy = loading || opening;

  return (
    <div className={`login-stage${opening ? " is-opening" : ""}`}>
      <div className="login-stage__behind" aria-hidden={!RevealUI}>
        {Shell && Dash ? (
          <div className="login-stage__reveal-scale">
            <Shell mode="app">
              <Dash />
            </Shell>
          </div>
        ) : null}
      </div>

      <div className="login-doors">
        <section className="login-door login-door--left relative hidden lg:flex flex-col justify-between p-10 text-white overflow-hidden bg-[#152018]">
          <div className="absolute inset-0 z-0" aria-hidden="true">
            <GridScan
              linesColor="#4d4757"
              scanColor="#7dd3fc"
              cells={8}
              depth={3}
              scanDuration={2.4}
              scanDelay={1.6}
              clickEffect="ping"
              lineThickness={1}
              lineStyle="solid"
              depthFade={0.6}
              shading={0.7}
              reflection={0.35}
              points
              scanDirection="forward"
              scanWidth={1}
              trail={0.5}
              glow={0.6}
              parallax={1}
              autoScan
              interactive
              enableWebcam={false}
              showPreview={false}
              intro
              lightMode={false}
              className="h-full w-full"
            />
          </div>
          <div className="relative z-10 flex items-center justify-between gap-4">
            <div className="flex items-center gap-3">
              <img src={Logo} alt="PentestAI" className="h-10 w-10 rounded-2xl object-contain" />
              <span className="font-display text-xl font-semibold">PentestAI</span>
            </div>
            <a
              href="/landing.html"
              className="shrink-0 rounded-full border border-white/25 bg-white/5 px-3.5 py-1.5 text-xs font-semibold tracking-wide text-white/85 backdrop-blur-sm transition hover:border-white/45 hover:bg-white/10 hover:text-white"
            >
              ← Back to home
            </a>
          </div>
          <div className="relative z-10 max-w-md rise">
            <p className="page-kicker text-white/60">Security workspace</p>
            <h1 className="mt-3 font-display text-4xl leading-tight font-semibold">
              Find weak spots before someone else does.
            </h1>
            <p className="mt-4 text-white/70 leading-relaxed">
              Launch network, web, and endpoint scans from one calm console — results stay with your team.
            </p>
          </div>
          <p className="relative z-10 text-xs text-white/40">PentestAI · private workspace</p>
        </section>

        <section className="login-door login-door--right relative flex items-center justify-center overflow-hidden px-6 py-12 bg-[#fffcf7]">
          <SoftCardWaves variant="glow" />
          <form
            onSubmit={handleSubmit}
            className="relative z-10 w-full max-w-md rise"
            aria-busy={busy}
          >
            <div className="lg:hidden flex items-center gap-2 mb-8">
              <img src={Logo} alt="PentestAI" className="h-9 w-9 rounded-[10px] object-contain" />
              <span className="font-display font-semibold text-lg">PentestAI</span>
            </div>
            <p className="page-kicker">Welcome back</p>
            <h2 className="page-title">Sign in</h2>
            <p className="page-sub">Use your workspace email to continue.</p>

            <div className="mt-8 space-y-4">
              <label className="block">
                <span className="text-sm font-medium mb-1.5 block">Email</span>
                <input
                  className="field"
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="you@company.com"
                  disabled={busy}
                  autoComplete="email"
                />
              </label>
              <label className="block">
                <span className="text-sm font-medium mb-1.5 block">Password</span>
                <input
                  className="field"
                  type="password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="••••••••"
                  disabled={busy}
                  autoComplete="current-password"
                />
              </label>
              <button className="btn btn-ink w-full mt-2" disabled={busy}>
                {opening ? "Entering…" : loading ? "Signing in…" : "Continue"}
              </button>
            </div>

            <div className="mt-5 flex items-center justify-center">
              <button
                type="button"
                onClick={handleDemo}
                disabled={busy}
                title="Browse the workspace in read-only demo mode"
                className="inline-flex items-center gap-2 rounded-full border border-line bg-white/80 px-3.5 py-2 text-xs font-semibold text-mute shadow-sm transition hover:border-accent/40 hover:text-ink disabled:opacity-50"
              >
                <HiOutlineEye className="h-4 w-4 text-accent" aria-hidden />
                Try demo (read-only)
              </button>
            </div>

            <p className="mt-8 text-sm text-mute">
              New here?{" "}
              <Link to="/register" className="text-accent font-semibold underline-offset-2 hover:underline">
                Create a workspace
              </Link>
              {" · "}
              <a href="/landing.html" className="text-accent font-semibold underline-offset-2 hover:underline">
                Back to home
              </a>
            </p>
          </form>
        </section>
      </div>
    </div>
  );
};

export default Login;
