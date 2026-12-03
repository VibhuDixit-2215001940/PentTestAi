import React from 'react';
import { Navigate } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import FullscreenLoader from './FullscreenLoader';

const ProtectedRoute = ({ children }) => {
  const { isAuthenticated, loading } = useAuth();

  if (loading) return <FullscreenLoader />; // Show loading while checking auth

  return isAuthenticated ? children : <Navigate to="/login" />;
};

export default ProtectedRoute;