import React, { createContext, useCallback, useEffect, useState } from "react";
import { authApi } from "../services/api";
import { ROLE_RANK, type Role, type User } from "../types";

interface AuthContextValue {
  user: User | null;
  role: Role | null;
  loading: boolean;
  hasMinRole: (minRole: Role) => boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, password: string, role?: Role) => Promise<void>;
  logout: () => Promise<void>;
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
    const pair = await authApi.login(email, password);
    localStorage.setItem("hr_access_token", pair.access_token);
    localStorage.setItem("hr_refresh_token", pair.refresh_token);
    setUser(pair.user);
  };

  const register = async (email: string, password: string, role: Role = "EMPLOYEE") => {
    const pair = await authApi.register(email, password, role);
    localStorage.setItem("hr_access_token", pair.access_token);
    localStorage.setItem("hr_refresh_token", pair.refresh_token);
    setUser(pair.user);
  };

  const logout = async () => {
    try {
      await authApi.logout();
    } finally {
      localStorage.removeItem("hr_access_token");
      localStorage.removeItem("hr_refresh_token");
      setUser(null);
    }
  };

  const hasMinRole = (minRole: Role): boolean => {
    if (!user) return false;
    return (ROLE_RANK[user.role] ?? 0) >= ROLE_RANK[minRole];
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        role: user?.role ?? null,
        loading,
        hasMinRole,
        login,
        register,
        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};
