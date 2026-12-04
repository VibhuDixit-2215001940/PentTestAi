import React from 'react';
import { useRoutes, Navigate } from 'react-router-dom';
import AppShell from '../components/AppShell';
import AboutUs from '../settingsection/AboutUs';
import SMTP from '../settingsection/SMTP';
import ScannerHealth from '../settingsection/ScannerHealth';
import Notification from '../settingsection/Notification';

function SettingPanel() {
  const routes = [
    { path: '', element: <Navigate to="/setting/About" /> },
    { path: 'About', element: <AboutUs /> },
    { path: 'SMTP', element: <SMTP /> },
    { path: 'ScannerHealth', element: <ScannerHealth /> },
    { path: 'Notification', element: <Notification /> },
    { path: '*', element: <Navigate to="/setting/About" /> },
  ];

  return <AppShell mode="settings">{useRoutes(routes)}</AppShell>;
}

export default SettingPanel;
