import { useState } from "react";
import { useAuth } from "../contexts/AuthContext";
import { useNavigate, Link } from "react-router-dom";
import toast from "react-hot-toast";
import Logo from "../assets/PentestAI.svg";
import GridScan from "../components/GridScan";
import SoftCardWaves from "../components/SoftCardWaves";
import "./Login.css";

const Register = () => {
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const { register } = useAuth();
  const navigate = useNavigate();

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!name || !email || !password) {
      toast.error("All fields are required");
      return;
    }
    setLoading(true);
    try {
      const response = await register(name, email, password);
      toast.success(response.message || "Account created");
      navigate("/login");
    } catch (error) {
      toast.error(error.message || "Unable to register");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="login-stage">
      <div className="login-doors">
        {/* Left — branding + GridScan (same as login) */}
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

        {/* Right — create account form + same SoftCardWaves as inner panels */}
        <section className="login-door login-door--right relative flex items-center justify-center overflow-hidden px-6 py-12 bg-[#fffcf7]">
          <SoftCardWaves variant="glow" />
          <form onSubmit={handleSubmit} className="relative z-10 w-full max-w-md rise" aria-busy={loading}>
            <div className="lg:hidden flex items-center justify-between gap-3 mb-8">
              <div className="flex items-center gap-2">
                <img src={Logo} alt="PentestAI" className="h-9 w-9 rounded-[10px] object-contain" />
                <span className="font-display font-semibold text-lg">PentestAI</span>
              </div>
              <a
                href="/landing.html"
                className="shrink-0 text-xs font-semibold text-accent underline-offset-2 hover:underline"
              >
                ← Back to home
              </a>
            </div>
            <p className="page-kicker">Get started</p>
            <h2 className="page-title">Create workspace</h2>
            <p className="page-sub">One account. Scans, reports, and inbox in one place.</p>

            <div className="mt-8 space-y-4">
              <label className="block">
                <span className="text-sm font-medium mb-1.5 block">Full name</span>
                <input
                  className="field"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="Your name"
                  disabled={loading}
                  autoComplete="name"
                />
              </label>
              <label className="block">
                <span className="text-sm font-medium mb-1.5 block">Work email</span>
                <input
                  className="field"
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="you@company.com"
                  disabled={loading}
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
                  placeholder="At least 8 characters"
                  disabled={loading}
                  autoComplete="new-password"
                />
              </label>
              <button className="btn btn-ink w-full mt-2" disabled={loading}>
                {loading ? "Creating…" : "Create account"}
              </button>
            </div>

            <p className="mt-8 text-sm text-mute">
              Already have access?{" "}
              <Link to="/login" className="text-accent font-semibold underline-offset-2 hover:underline">
                Sign in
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

export default Register;
