import React, { createContext, useState, useContext, useEffect } from 'react';
import { postAPI } from '../caller/axiosUrls';
import { jwtDecode } from 'jwt-decode';
import toast from 'react-hot-toast';

// Create AuthContext
const AuthContext = createContext();

// Custom hook for consuming AuthContext
export const useAuth = () => useContext(AuthContext);

export const AuthProvider = ({ children }) => {
  const [token, setToken] = useState(() => localStorage.getItem('access_token'));
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);


  // Effect: Fetch user data on token change
  useEffect(() => {
    if (token) {
      localStorage.setItem('access_token', token);

      // Decode JWT to extract user info OR fetch user details
      try {
        const decoded = jwtDecode(token); // Extract user ID, email, etc.
        const decodedUser = {
          id: decoded.sub,
          email: decoded.email,
          name: decoded.name,
          premium_key: decoded.premium_key
        };
        setUser(decodedUser);
        console.log("this is the decoded data ", decodedUser);
      } catch (error) {
        toast.error("Session expired. Please login again!");
        logout();  // If token is invalid, logout user
      }
    } else {
      localStorage.removeItem('access_token');
      setUser(null);
    }
    setLoading(false); // Ensure loading is false
  }, [token]);

  // Login function: calls FastAPI endpoint
  const login = async (email, password) => {
    try {
      const response = await postAPI('/auth/signin', { email, password });
      setToken(response.access_token);
      return response;
    } catch (error) {
      throw error;
    }
  };

  // Register function
  const register = async (name, email, password) => {
    try {
      const response = await postAPI('/auth/signup', { name, email, password });
      return response; // Successful response
    } catch (error) {
      throw error; // Propagate error to component
    }
  };

  // Logout function
  const logout = (redirect = true) => {
    setToken(null);
    localStorage.removeItem('access_token');
    setUser(null);
    if (redirect) {
      setTimeout(() => {
        window.location.href = "/login";
      }, 1000);
    }
  };

  return (
    <AuthContext.Provider value={{ token, user, loading, login, register, logout, isAuthenticated: !!token }}>
      {children}
    </AuthContext.Provider>
  );
};