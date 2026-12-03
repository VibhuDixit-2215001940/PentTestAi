import React, { useState } from 'react';
import { useAuth } from '../contexts/AuthContext';
import { useNavigate, useRoutes, Navigate } from 'react-router-dom';
import AllScans from '../section/AllScans';
import Trash from '../section/Trash';
import Results from '../section/Results';
import Sidebar from '../section/Sidebar';
import Dashboard from '../section/Dashboard';
import Topbar from '../section/Topbar';
import Profile from './Profile.jsx';
import Scaninfo from '../section/Scaninfo.jsx';
import NewScans from '../section/NewScans.jsx';
import HelpDesk from '../section/HelpDesk.jsx';
import HostDiscovery from '../section/HostDiscovery.jsx';
import NetworkScan from '../section/NetworkScan.jsx';
import WebApplication from '../section/WebApplication.jsx';
import EndpointScan from '../section/EndpointScan.jsx';

const Panel = () => {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [activeSection, setActiveSection] = useState('Dashboard');

  const handleLogout = () => {
    logout(false);
    navigate('/login');
  };

  const routes = [
    { path: '', element: <Navigate to="/panel/dashboard" /> },
    { path: 'dashboard', element: <Dashboard /> },
    { path: 'allscan', element: <AllScans /> },
    { path: 'trash', element: <Trash /> },
    { path: 'scan/:scanId/report/:resultId', element: <Results /> },
    { path: 'profile', element: <Profile /> },
    { path: 'scan/:scanId', element: <Scaninfo /> },
    { path: 'newscan', element: <NewScans /> },
    { path: 'newscan/hostDiscovery', element: <HostDiscovery /> },
    { path: 'newscan/networkscan', element: <NetworkScan /> },
    { path: 'newscan/webapplication', element: <WebApplication /> },
    { path: 'newscan/endpointscan', element: <EndpointScan /> },
    { path: 'helpcenter&faq', element: <HelpDesk /> },
  ];

  const element = useRoutes(routes);

  return (
    <div className="overflow-hidden flex w-screen h-screen bg-surface">
      <Sidebar
        setActiveSection={setActiveSection}
        activeSection={activeSection}
        handleLogout={handleLogout}
      />
      <div className="overflow-hidden flex-1 flex flex-col relative">
        <Topbar user={user} setActiveSection={setActiveSection} activeSection={activeSection} />
        <div className="overflow-y-auto flex-1 relative z-10 p-6">
          {element}
        </div>
      </div>
    </div>
  );
};

export default Panel;
