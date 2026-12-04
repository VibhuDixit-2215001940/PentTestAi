import './App.css'
import { useState, useEffect } from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import { Toaster } from 'react-hot-toast';
import ProtectedRoute from './components/ProtectedRoute';
import Panel from './pages/Panel';
import Login from './pages/Login';
import Register from './pages/Register';
import HomeGate from './pages/HomeGate';
import { getAPI } from './caller/axiosUrls';
import ServiceDown from './components/ServiceDown';
import SettingPanel from './pages/SettingPanel.jsx';
import axios from 'axios';

function App() {
  // Optimistic: render app immediately; flip to down only after a failed check
  const [isBackendLive, setIsBackendLive] = useState(true);
  const [isChecking, setIsChecking] = useState(false);

  const checkBackend = async () => {
    if (isChecking) return;
    setIsChecking(true);
    try {
      await getAPI('/');
      setIsBackendLive(true);
    } catch {
      setIsBackendLive(false);
    } finally {
      setIsChecking(false);
    }
  };

  useEffect(() => {
    checkBackend();
    const interval = setInterval(checkBackend, 5000);
    return () => clearInterval(interval);
  }, []);

  useEffect(() => {
    const backendUrl = import.meta.env.VITE_BACKEND || "http://localhost:5032";
    const sendHeartbeat = () => {
      const activeScanId = sessionStorage.getItem('active_scan_id');
      const token = localStorage.getItem("access_token");
      if (activeScanId && token) {
        axios.post(`${backendUrl}/scan_result/heartbeat/${activeScanId}`, {}, {
          headers: { Authorization: `Bearer ${token}` }
        }).catch(() => {});
      }
    };
    sendHeartbeat();
    const heartbeatInterval = setInterval(sendHeartbeat, 5000);
    return () => clearInterval(heartbeatInterval);
  }, []);

  return (
    <>
      <Toaster
        position="top-center"
        toastOptions={{
          className: "pentest-toast",
          duration: 3500,
          success: { iconTheme: { primary: "#0b6e4f", secondary: "#fffcf7" } },
          error: { iconTheme: { primary: "#c45c26", secondary: "#fffcf7" } },
        }}
      />
      <Router>
        <Routes>
          <Route path="/" element={<HomeGate backendLive={isBackendLive} />} />
          <Route path="/login" element={!isBackendLive ? <ServiceDown /> : <Login />} />
          <Route path="/register" element={!isBackendLive ? <ServiceDown /> : <Register />} />
          <Route path="/panel/*" element={
            !isBackendLive ? <ServiceDown /> : (
              <ProtectedRoute>
                <Panel />
              </ProtectedRoute>
            )
          } />
          <Route path="/setting/*" element={
            !isBackendLive ? <ServiceDown /> : (
              <ProtectedRoute>
                <SettingPanel />
              </ProtectedRoute>
            )
          } />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </Router>
    </>
  )
}

export default App
