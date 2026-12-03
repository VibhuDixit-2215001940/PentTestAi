import './App.css'
import { useState, useEffect } from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import { Toaster } from 'react-hot-toast';
import ProtectedRoute from './components/ProtectedRoute';
import Panel from './pages/Panel';
import Login from './pages/Login';
import Register from './pages/Register';
import { getAPI } from './caller/axiosUrls';
import ServiceDown from './components/ServiceDown';
import SettingPanel from './pages/SettingPanel.jsx';
import FullscreenLoader from './components/FullscreenLoader';
import axios from 'axios';

function App() {
  const [isChecking, setIsChecking] = useState(false);
  const [isBackendLive, setIsBackendLive] = useState(null);

  const checkBackend = async () => {
    if (isChecking) return;

    setIsChecking(true);
    try {
      await getAPI('/');
      setIsBackendLive(true);
    } catch (error) {
      setIsBackendLive(false);
    } finally {
      setIsChecking(false);
    }
  };

  useEffect(() => {
    checkBackend();

    const interval = setInterval(() => {
      checkBackend();
    }, 5000);

    return () => clearInterval(interval);
  }, []);

  // Global Heartbeat for active scan
  // This allows scans to survive refreshes but terminate if the tab is permanently closed.
  useEffect(() => {
    const backendUrl = import.meta.env.VITE_BACKEND || "http://localhost:5032";

    const sendHeartbeat = () => {
      const activeScanId = sessionStorage.getItem('active_scan_id');
      const token = localStorage.getItem("access_token");
      if (activeScanId && token) {
        axios.post(`${backendUrl}/scan_result/heartbeat/${activeScanId}`, {}, {
          headers: { Authorization: `Bearer ${token}` }
        }).catch(err => {
          if (err.response?.status === 401) {
            console.debug("Heartbeat unauthorized - session likely expired");
          } else {
            console.debug("Heartbeat failed", err);
          }
        });
      }
    };

    // Initial heartbeat
    sendHeartbeat();

    const heartbeatInterval = setInterval(sendHeartbeat, 5000);

    return () => clearInterval(heartbeatInterval);
  }, []);

  return (
    <>
      <Toaster position='bottom-right' />
      {(isBackendLive === null) ? <FullscreenLoader /> : !isBackendLive ? <ServiceDown /> :
        <Router>
          <Routes>
            <Route path="/" element={<Navigate to="/panel" />} />
            <Route path="/login" element={<Login />} />
            <Route path="/register" element={<Register />} />
            <Route path="/panel/*" element={
              <ProtectedRoute>
                <Panel />
              </ProtectedRoute>
            }
            />
            <Route path="/setting/*" element={
              <ProtectedRoute>
                <SettingPanel />
              </ProtectedRoute>
            } />
            <Route path="*" element={<Navigate to="/panel" />} />
          </Routes>
        </Router>}
    </>
  )
}

export default App
