import axios from 'axios';

export const api = axios.create({
    baseURL: import.meta.env.VITE_API_URL || '',
    withCredentials: true,
    headers: {
        'Accept': 'application/json',
        'Content-Type': 'application/json',
    },
});

// Auth token interceptor
api.interceptors.request.use((config) => {
    const token = localStorage.getItem('auth_token');
    if (token) {
        config.headers['Authorization'] = `Bearer ${token}`;
    }
    return config;
});

// Error interceptor
api.interceptors.response.use(
    (response) => response,
    (error) => {
        // Редирект на /auth только если 401 и это не запрос авторизации
        if (error.response?.status === 401 && !error.config?.url?.includes('/auth/login')) {
            localStorage.removeItem('auth_token');
            window.location.href = '/dashboard/auth';
        }
        return Promise.reject(error);
    }
);
