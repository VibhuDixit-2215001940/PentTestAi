import React, { useState } from 'react';
import { useAuth } from '../contexts/AuthContext';
import { useRoutes, Navigate } from 'react-router-dom';
import AboutUs from '../settingsection/AboutUs';
import SMTP from '../settingsection/SMTP';
import ScannerHealth from '../settingsection/ScannerHealth';
import Notification from '../settingsection/Notification';
import SettingSidebar from '../section/SettingSidebar';
import Topbar from '../section/Topbar';

function SettingPanel() {
  const { user } = useAuth();
  const [activeSection, setActiveSection] = useState('About');

  const routes = [
    { path: '', element: <Navigate to="/setting/About" /> },
    { path: 'About', element: <AboutUs /> },
    { path: 'SMTP', element: <SMTP /> },
    { path: 'ScannerHealth', element: <ScannerHealth /> },
    { path: 'Notification', element: <Notification /> },
    { path: "*", element: <Navigate to='/setting/About' /> }
  ];
  const element = useRoutes(routes);

  return (
    <div className="overflow-hidden flex w-screen h-screen bg-surface">
      <SettingSidebar setActiveSection={setActiveSection} activeSection={activeSection} />
      <div className="overflow-hidden flex-1 flex flex-col relative">
        <Topbar user={user} setActiveSection={setActiveSection} activeSection={activeSection} />
        <div className="overflow-y-auto flex-1 relative z-10 p-6">
          {element}
        </div>
      </div>
    </div>
  );
}

export default SettingPanel;
