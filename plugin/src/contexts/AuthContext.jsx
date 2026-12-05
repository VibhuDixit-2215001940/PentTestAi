import React, { createContext, useState, useContext, useEffect, useCallback } from 'react';
import { postAPI } from '../caller/axiosUrls';
import { jwtDecode } from 'jwt-decode';
import toast from 'react-hot-toast';

const AuthContext = createContext();

export const useAuth = () => useContext(AuthContext);

const readToken = () => localStorage.getItem('access_token');

const userFromToken = (token) => {
  if (!token) return null;
  try {
    const decoded = jwtDecode(token);
    return {
      id: decoded.sub,
      email: decoded.email,
      name: decoded.name,
      premium_key: decoded.premium_key,
    };
  } catch {
    return null;
  }
};

export const AuthProvider = ({ children }) => {
  const [token, setToken] = useState(readToken);
  const [user, setUser] = useState(() => userFromToken(readToken()));
  const loading = false;

  const logout = useCallback((redirect = true) => {
    setToken(null);
    localStorage.removeItem('access_token');
    setUser(null);
    if (redirect) {
      setTimeout(() => {
        window.location.href = '/login';
      }, 1000);
    }
  }, []);

  useEffect(() => {
    if (token) {
      localStorage.setItem('access_token', token);
      const decodedUser = userFromToken(token);
      if (decodedUser) {
        setUser(decodedUser);
      } else {
        toast.error('Session expired. Please login again!');
        logout(false);
      }
    } else {
      localStorage.removeItem('access_token');
      setUser(null);
    }
  }, [token, logout]);

  const login = async (email, password) => {
    const response = await postAPI('/auth/signin', { email, password });
    setToken(response.access_token);
    return response;
  };

  const loginDemo = async () => {
    const response = await postAPI('/auth/demo', {});
    setToken(response.access_token);
    return response;
  };

  const register = async (name, email, password) => {
    return postAPI('/auth/signup', { name, email, password });
  };

  return (
    <AuthContext.Provider
      value={{
        token,
        user,
        loading,
        login,
        loginDemo,
        register,
        logout,
        isAuthenticated: !!token,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};
