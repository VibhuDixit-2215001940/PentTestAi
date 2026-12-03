import { useState } from "react";
import { useAuth } from "../contexts/AuthContext";
import { useNavigate, Link } from 'react-router-dom';
import toast from "react-hot-toast";
import Logo from '../assets/PentestAI.svg';

const Login = () => {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [loading, setLoading] = useState(false);
  const { login } = useAuth();
  const navigate = useNavigate();

  const validateEmail = (value) =>
    /^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$/.test(value);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!validateEmail(email)) {
      toast.error("Enter a valid email address");
      return;
    }
    if (!password) {
      toast.error("Password is required");
      return;
    }

    setLoading(true);
    try {
      const response = await login(email, password);
      toast.success(response.message || "Logged in");
      navigate('/panel');
    } catch (error) {
      toast.error(error.message || "Unable to log in");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center px-4">
      <div className="w-full max-w-md card-surface p-8">
        <div className="flex flex-col items-center text-center mb-8">
          <img src={Logo} alt="PentestAI" className="h-14 w-14 object-contain mb-4" />
          <h1 className="font-display text-3xl font-semibold tracking-tight text-surface-ink">PentestAI</h1>
          <p className="mt-2 text-sm text-surface-muted">Sign in to your security workspace</p>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-surface-ink mb-1.5">Email</label>
            <input
              className="form-input"
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="you@company.com"
              autoComplete="email"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-surface-ink mb-1.5">Password</label>
            <input
              className="form-input"
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="••••••••"
              autoComplete="current-password"
            />
          </div>
          <button className="btn-primary" type="submit" disabled={loading}>
            {loading ? "Signing in..." : "Sign in"}
          </button>
        </form>

        <p className="mt-6 text-center text-sm text-surface-muted">
          No account?{" "}
          <Link to="/register" className="text-brand-700 font-medium hover:underline">
            Create one
          </Link>
        </p>
      </div>
    </div>
  );
};

export default Login;
