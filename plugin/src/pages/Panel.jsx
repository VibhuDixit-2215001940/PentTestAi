import React from 'react';
import { useRoutes, Navigate } from 'react-router-dom';
import AppShell from '../components/AppShell';
import AllScans from '../section/AllScans';
import Trash from '../section/Trash';
import Results from '../section/Results';
import Dashboard from '../section/Dashboard';
import Profile from './Profile.jsx';
import Scaninfo from '../section/Scaninfo.jsx';
import NewScans from '../section/NewScans.jsx';
import HelpDesk from '../section/HelpDesk.jsx';
import HostDiscovery from '../section/HostDiscovery.jsx';
import NetworkScan from '../section/NetworkScan.jsx';
import PingOnly from '../section/PingOnly.jsx';
import WebApplication from '../section/WebApplication.jsx';
import EndpointScan from '../section/EndpointScan.jsx';
import Iso from '../section/Iso.jsx';

const Panel = () => {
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
    { path: 'newscan/hostdiscovery', element: <HostDiscovery /> },
    { path: 'newscan/pingonly', element: <PingOnly /> },
    { path: 'newscan/networkscan', element: <NetworkScan /> },
    { path: 'newscan/webapplication', element: <WebApplication /> },
    { path: 'newscan/endpointscan', element: <EndpointScan /> },
    { path: 'newscan/iso', element: <Iso /> },
    { path: 'helpcenter&faq', element: <HelpDesk /> },
  ];

  const element = useRoutes(routes);

  return <AppShell mode="app">{element}</AppShell>;
};

export default Panel;
