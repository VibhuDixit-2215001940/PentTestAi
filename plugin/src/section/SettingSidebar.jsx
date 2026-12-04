import React from 'react'
import { useNavigate } from 'react-router-dom';
import Logo from '../assets/PentestAI.svg'
import { FaCrown } from "react-icons/fa";

function SettingSidebar({ setActiveSection, activeSection }) {
  const navigate = useNavigate();

  const handleSectionClick = (section) => {
    setActiveSection(section);
    navigate(`/setting/${section.toLowerCase().replace(/\s+/g, '').replace(/s$/, '')}`);
  };

  return (
    <aside className="w-64 h-screen flex flex-col border-r border-surface-border bg-white/90 backdrop-blur-sm">
      <div className="px-5 pt-6 pb-4 flex items-center gap-3">
        <img src={Logo} alt="PentestAI" className="h-9 w-9 rounded-[10px] object-contain" />
        <div>
          <p className="font-display text-lg font-semibold tracking-tight text-surface-ink">Settings</p>
          <p className="text-xs text-surface-muted">PentestAI</p>
        </div>
      </div>

      <nav className="flex-1 px-3 mt-2 space-y-1">
        {["About", "SMTP", "Scanner Health", "Notification"].map((section) => {
          const isActive = activeSection === section;
          return (
            <button
              key={section}
              onClick={() => handleSectionClick(section)}
              className={`w-full text-left px-3 py-2.5 rounded-xl text-sm font-medium transition flex items-center gap-2
                ${isActive
                  ? 'bg-brand-50 text-brand-700'
                  : 'text-surface-muted hover:bg-surface hover:text-surface-ink'
                }`}
            >
              <span>{section}</span>
              {section === "Scanner Health" && <FaCrown className="text-amber-500" size={12} />}
            </button>
          );
        })}
      </nav>
    </aside>
  );
}

export default SettingSidebar;
