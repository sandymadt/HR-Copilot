import React from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AuthProvider } from "./context/AuthContext";
import { ThemeProvider } from "./context/ThemeContext";
import { useAuth } from "./hooks/useAuth";
import { Spinner } from "./components/ui/Spinner";
import { Login } from "./pages/Login";
import { Dashboard } from "./pages/Dashboard";
import { Employees } from "./pages/Employees";
import { Leaves } from "./pages/Leaves";
import { Analytics } from "./pages/Analytics";
import { PolicyLibrary } from "./pages/PolicyLibrary";
import { Onboarding } from "./pages/Onboarding";
import { AIChat } from "./pages/AIChat";
import { Profile } from "./pages/Profile";
import { AdminSettings } from "./pages/AdminSettings";
import type { Role } from "./types";

const RoleRoute: React.FC<{ minRole?: Role; children: React.ReactNode }> = ({
  minRole = "EMPLOYEE",
  children,
}) => {
  const { user, loading, hasMinRole } = useAuth();
  if (loading) return <Spinner label="Restoring session..." />;
  if (!user) return <Navigate to="/login" replace />;
  if (!hasMinRole(minRole)) return <Navigate to="/chat" replace />;
  return <>{children}</>;
};

export const App: React.FC = () => (
  <ThemeProvider>
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<Login />} />
          <Route
            path="/"
            element={
              <RoleRoute minRole="HR_EXECUTIVE">
                <Dashboard />
              </RoleRoute>
            }
          />
          <Route
            path="/chat"
            element={
              <RoleRoute>
                <AIChat />
              </RoleRoute>
            }
          />
          <Route
            path="/employees"
            element={
              <RoleRoute minRole="HR_EXECUTIVE">
                <Employees />
              </RoleRoute>
            }
          />
          <Route
            path="/leaves"
            element={
              <RoleRoute>
                <Leaves />
              </RoleRoute>
            }
          />
          <Route
            path="/onboarding"
            element={
              <RoleRoute>
                <Onboarding />
              </RoleRoute>
            }
          />
          <Route
            path="/policies"
            element={
              <RoleRoute>
                <PolicyLibrary />
              </RoleRoute>
            }
          />
          <Route
            path="/analytics"
            element={
              <RoleRoute minRole="HR_EXECUTIVE">
                <Analytics />
              </RoleRoute>
            }
          />
          <Route
            path="/profile"
            element={
              <RoleRoute>
                <Profile />
              </RoleRoute>
            }
          />
          <Route
            path="/admin"
            element={
              <RoleRoute minRole="ADMIN">
                <AdminSettings />
              </RoleRoute>
            }
          />
          <Route path="*" element={<Navigate to="/chat" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  </ThemeProvider>
);

export default App;
