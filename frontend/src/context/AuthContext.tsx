import React, { createContext, useContext, useEffect, useState } from 'react';
import { api } from '../lib/api';
import { RoleCode, User } from '../types';

interface AuthContextType {
  user: User | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<User>;
  logout: () => Promise<void>;
  refreshProfile: () => Promise<void>;
  hasPermission: (perm: string | string[]) => boolean;
  hasRole: (...roles: RoleCode[]) => boolean;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<User | null>(() => {
    const saved = localStorage.getItem('fg_user');
    try {
      return saved ? JSON.parse(saved) : null;
    } catch {
      return null;
    }
  });
  const [loading, setLoading] = useState<boolean>(true);

  const refreshProfile = async () => {
    const token = localStorage.getItem('fg_access_token');
    if (!token) {
      setUser(null);
      setLoading(false);
      return;
    }
    try {
      const res = await api.get<User>('/auth/me/');
      setUser(res.data);
      localStorage.setItem('fg_user', JSON.stringify(res.data));
    } catch {
      localStorage.removeItem('fg_access_token');
      localStorage.removeItem('fg_refresh_token');
      localStorage.removeItem('fg_user');
      setUser(null);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    refreshProfile();
  }, []);

  const login = async (email: string, password: string): Promise<User> => {
    const res = await api.post('/auth/login/', { email, password });
    localStorage.setItem('fg_access_token', res.data.access);
    localStorage.setItem('fg_refresh_token', res.data.refresh);
    localStorage.setItem('fg_user', JSON.stringify(res.data.user));
    setUser(res.data.user);
    return res.data.user;
  };

  const logout = async () => {
    try {
      const refresh = localStorage.getItem('fg_refresh_token');
      await api.post('/auth/logout/', { refresh });
    } catch {
      // ignore logout error
    } finally {
      localStorage.removeItem('fg_access_token');
      localStorage.removeItem('fg_refresh_token');
      localStorage.removeItem('fg_user');
      setUser(null);
    }
  };

  const hasPermission = (perm: string | string[]): boolean => {
    if (!user) return false;
    if (user.primary_role === 'SUPER_ADMIN') return true;
    const list = Array.isArray(perm) ? perm : [perm];
    return list.some((p) => user.effective_permissions?.includes(p));
  };

  const hasRole = (...roles: RoleCode[]): boolean => {
    if (!user) return false;
    return roles.includes(user.primary_role);
  };

  return (
    <AuthContext.Provider value={{ user, loading, login, logout, refreshProfile, hasPermission, hasRole }}>
      {children}
    </AuthContext.Provider>
  );
};

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider');
  return ctx;
}

// AuthProvider synchronizes effective_permissions on session boot and login
