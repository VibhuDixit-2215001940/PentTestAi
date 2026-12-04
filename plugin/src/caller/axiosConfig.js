import axios from 'axios';
import toast from 'react-hot-toast';
import { jwtDecode } from 'jwt-decode';

// Create Axios instance
const instance = axios.create({
    baseURL: import.meta.env.VITE_BACKEND || 'http://localhost:5032',
    headers: { 'Content-Type': 'application/json' },
    withCredentials: true,
});

// Function to check token expiry
const isTokenExpired = (token) => {
    try {
        const { exp } = jwtDecode(token);
        return exp * 1000 < Date.now();
    } catch (error) {
        return true;
    }
};

// Function to handle 401 and force login
const handleUnauthorized = (message) => {
    localStorage.removeItem('access_token');
    toast.error(message || "Session expired. Please login again!");
    setTimeout(() => {
        window.location.href = "/login";
    }, 1000);
};

// Request Interceptor: Attach Token to Headers
instance.interceptors.request.use(
    (config) => {
        const accessToken = localStorage.getItem("access_token");
        if (accessToken) {
            if (isTokenExpired(accessToken)) {
                handleUnauthorized();
                return Promise.reject({ message: "Unauthorized request - Token expired" });
            }
            config.headers.Authorization = `Bearer ${accessToken}`;
        }
        return config;
    },
    (error) => Promise.reject(error)
);

// Response Interceptor: Handle 401 Unauthorized
instance.interceptors.response.use(
    (response) => response,
    (error) => {
        if (error.response) {
            const { status, data } = error.response;

            if (status === 401) {
                handleUnauthorized(data.detail || data.message);
                return Promise.resolve(error.response);
            }
        }
        return Promise.reject(error);
    }
);

export default instance;