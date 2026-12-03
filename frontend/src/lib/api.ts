import axios from 'axios';

const API_BASE = '/api/v1';

export const api = axios.create({
  baseURL: API_BASE,
  headers: {
    'Content-Type': 'application/json',
  },
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('fg_access_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

let isRefreshing = false;
let failedQueue: Array<{ resolve: (t: string) => void; reject: (e: unknown) => void }> = [];

const processQueue = (error: unknown, token: string | null = null) => {
  failedQueue.forEach((p) => {
    if (error) p.reject(error);
    else if (token) p.resolve(token);
  });
  failedQueue = [];
};

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const original = error.config;
    if (error.response?.status === 401 && !original._retry && !original.url?.includes('/auth/login/')) {
      const refresh = localStorage.getItem('fg_refresh_token');
      if (!refresh) {
        localStorage.removeItem('fg_access_token');
        localStorage.removeItem('fg_user');
        return Promise.reject(error);
      }

      if (isRefreshing) {
        return new Promise((resolve, reject) => {
          failedQueue.push({
            resolve: (t: string) => {
              original.headers.Authorization = `Bearer ${t}`;
              resolve(api(original));
            },
            reject,
          });
        });
      }

      original._retry = true;
      isRefreshing = true;

      try {
        const res = await axios.post(`${API_BASE}/auth/token/refresh/`, { refresh });
        const newAccess = res.data.access;
        localStorage.setItem('fg_access_token', newAccess);
        if (res.data.refresh) {
          localStorage.setItem('fg_refresh_token', res.data.refresh);
        }
        processQueue(null, newAccess);
        original.headers.Authorization = `Bearer ${newAccess}`;
        return api(original);
      } catch (err) {
        processQueue(err, null);
        localStorage.removeItem('fg_access_token');
        localStorage.removeItem('fg_refresh_token');
        localStorage.removeItem('fg_user');
        window.location.href = '/login';
        return Promise.reject(err);
      } finally {
        isRefreshing = false;
      }
    }
    return Promise.reject(error);
  }
);

export function getErrorMessage(err: unknown, fallback = 'An unexpected error occurred.'): string {
  if (axios.isAxiosError(err)) {
    const data = err.response?.data;
    if (typeof data === 'string') return data;
    if (data?.detail) return String(data.detail);
    if (data && typeof data === 'object') {
      const firstKey = Object.keys(data)[0];
      if (firstKey) {
        const v = data[firstKey];
        return Array.isArray(v) ? `${firstKey}: ${v[0]}` : `${firstKey}: ${String(v)}`;
      }
    }
  }
  return fallback;
}

// Handles queued 401 token refresh retries without concurrent refresh storms
