import React from 'react';
import { useNavigate } from "react-router-dom";
import { IoSettingsSharp } from "react-icons/io5";
import { FaUserAlt } from "react-icons/fa";
import { IoHome } from "react-icons/io5";

const Topbar = ({ user }) => {
  const navigate = useNavigate();
  const getGreeting = () => {
    const hours = new Date().getHours();
    if (hours < 12) return "Good morning";
    if (hours < 16) return "Good afternoon";
    return "Good evening";
  };

  return (
    <header className="w-full border-b border-surface-border bg-white/80 backdrop-blur-sm px-6 py-4 flex items-center justify-between">
      <div>
        <p className="text-lg font-display font-semibold text-surface-ink">
          {getGreeting()}, {user ? user.name : "User"}
        </p>
        <p className="text-sm text-surface-muted">Manage scans and findings</p>
      </div>

      <div className="flex items-center gap-2">
        <button
          onClick={() => navigate("/panel")}
          className="h-10 w-10 rounded-xl text-surface-muted hover:bg-surface hover:text-surface-ink transition flex items-center justify-center"
          title="Home"
        >
          <IoHome size={18} />
        </button>
        <button
          onClick={() => navigate("/setting/")}
          className="h-10 w-10 rounded-xl text-surface-muted hover:bg-surface hover:text-surface-ink transition flex items-center justify-center"
          title="Settings"
        >
          <IoSettingsSharp size={18} />
        </button>
        <button
          onClick={() => navigate("/panel/profile")}
          className="h-10 w-10 rounded-xl text-surface-muted hover:bg-surface hover:text-surface-ink transition flex items-center justify-center"
          title="Profile"
        >
          <FaUserAlt size={16} />
        </button>
      </div>
    </header>
  );
};

export default Topbar;
