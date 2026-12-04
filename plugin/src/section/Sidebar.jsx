import React from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import Logo from '../assets/PentestAI.svg';

const Sidebar = ({ handleLogout }) => {
  const navigate = useNavigate();
  const location = useLocation();

  const handleSectionClick = (section) => {
    navigate(`/panel/${section.toLowerCase().replace(/\s+/g, '').replace(/s$/, '')}`);
  };

  const items = ["Dashboard", "All Scans", "Trash", "Help Center & FAQ"];

  return (
    <aside className="w-64 h-screen flex flex-col border-r border-surface-border bg-white/90 backdrop-blur-sm">
      <div className="px-5 pt-6 pb-4 flex items-center gap-3">
        <img src={Logo} alt="PentestAI" className="h-9 w-9 rounded-[10px] object-contain" />
        <div>
          <p className="font-display text-lg font-semibold tracking-tight text-surface-ink">PentestAI</p>
          <p className="text-xs text-surface-muted">Security workspace</p>
        </div>
      </div>

      <nav className="flex-1 px-3 mt-2 space-y-1">
        {items.map((section) => {
          const sectionPath = section.toLowerCase().replace(/\s+/g, '').replace(/s$/, '');
          const isActive = location.pathname.includes(sectionPath);
          return (
            <button
              key={section}
              onClick={() => handleSectionClick(section)}
              className={`w-full text-left px-3 py-2.5 rounded-xl text-sm font-medium transition
                ${isActive
                  ? 'bg-brand-50 text-brand-700'
                  : 'text-surface-muted hover:bg-surface hover:text-surface-ink'
                }`}
            >
              {section}
            </button>
          );
        })}
      </nav>

      <div className="p-4">
        <button
          onClick={handleLogout}
          className="w-full rounded-xl border border-surface-border px-3 py-2.5 text-sm font-medium text-surface-ink hover:bg-surface transition"
        >
          Logout
        </button>
      </div>
    </aside>
  );
};

export default Sidebar;
