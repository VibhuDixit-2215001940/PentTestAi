import { Link } from "react-router-dom";
import Logo from "../assets/PentestAI.svg";

const ServiceDown = () => {
  return (
    <div className="relative min-h-screen overflow-hidden bg-[#080810] text-white">
      <div
        className="pointer-events-none absolute inset-0"
        aria-hidden="true"
        style={{
          background:
            "radial-gradient(ellipse 55% 45% at 50% 0%, rgba(11,110,79,0.28) 0%, transparent 60%), radial-gradient(ellipse 40% 35% at 80% 70%, rgba(97,220,163,0.08) 0%, transparent 55%), linear-gradient(180deg, #0c1210 0%, #080810 55%, #050508 100%)",
        }}
      />
      <div className="relative z-10 mx-auto flex min-h-screen max-w-lg flex-col items-center justify-center px-6 py-16 text-center">
        <img src={Logo} alt="PentestAI" className="mb-8 h-14 w-14 rounded-2xl object-contain" />
        <p className="page-kicker text-white/50">Workspace offline</p>
        <h1 className="mt-3 font-display text-3xl font-semibold tracking-tight sm:text-4xl">
          Can&apos;t reach the PentestAI API
        </h1>
        <p className="mt-4 text-sm leading-relaxed text-white/65 sm:text-base">
          The console is up, but the backend didn&apos;t answer. Check that the API is running and that{" "}
          <code className="rounded bg-white/10 px-1.5 py-0.5 text-[0.85em] text-[#61dca3]">
            VITE_BACKEND
          </code>{" "}
          points at a public URL in production.
        </p>
        <div className="mt-8 flex flex-wrap items-center justify-center gap-3">
          <button
            type="button"
            className="btn btn-ink"
            onClick={() => window.location.reload()}
          >
            Try again
          </button>
          <a href="/landing.html" className="btn btn-ghost border-white/20 text-white hover:bg-white/10">
            Back to home
          </a>
          <Link to="/login" className="text-sm font-semibold text-[#61dca3] underline-offset-2 hover:underline">
            Sign in anyway
          </Link>
        </div>
      </div>
    </div>
  );
};

export default ServiceDown;
