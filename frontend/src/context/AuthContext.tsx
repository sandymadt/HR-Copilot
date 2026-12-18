import React, { createContext, useCallback, useEffect, useState } from "react";
import { authApi } from "../services/api";
import type { User } from "../types";

interface AuthContextValue {
  user: User | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, password: string, fullName: string) => Promise<void>;
  logout: () => void;
}

export const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState<boolean>(true);

  const loadCurrentUser = useCallback(async () => {
    const token = localStorage.getItem("hr_access_token");
    if (!token) {
      setLoading(false);
      return;
    }
    try {
      const profile = await authApi.me();
      setUser(profile);
    } catch {
      localStorage.removeItem("hr_access_token");
      localStorage.removeItem("hr_refresh_token");
      setUser(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadCurrentUser();
  }, [loadCurrentUser]);

  const login = async (email: string, password: string) => {
    const res = await authApi.login(email, password);
    localStorage.setItem("hr_access_token", res.access_token);
    localStorage.setItem("hr_refresh_token", res.refresh_token);
    setUser(res.user);
  };

  const register = async (email: string, password: string, fullName: string) => {
    const res = await authApi.register(email, password, fullName);
    localStorage.setItem("hr_access_token", res.access_token);
    localStorage.setItem("hr_refresh_token", res.refresh_token);
    setUser(res.user);
  };

  const logout = () => {
    localStorage.removeItem("hr_access_token");
    localStorage.removeItem("hr_refresh_token");
    setUser(null);
  };

  return (
    <AuthContext.Provider value={{ user, loading, login, register, logout }}>
      {children}
    </AuthContext.Provider>
  );
};
