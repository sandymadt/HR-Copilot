import React from "react";
import { PageWrapper } from "../components/layout/PageWrapper";
import { Button } from "../components/ui/Button";
import { useAuth } from "../hooks/useAuth";
import { useTheme } from "../context/ThemeContext";

export const Profile: React.FC = () => {
  const { user } = useAuth();
  const { darkMode, toggleDarkMode } = useTheme();

  return (
    <PageWrapper title="My Profile">
      <div className="max-w-2xl space-y-6">
        <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900">
          <h2 className="text-base font-semibold text-slate-900 dark:text-white">Account Info</h2>
          <dl className="mt-4 grid gap-3 text-sm sm:grid-cols-2">
            <div>
              <dt className="text-xs text-slate-500">Email</dt>
              <dd className="font-medium text-slate-900 dark:text-white">{user?.email}</dd>
            </div>
            <div>
              <dt className="text-xs text-slate-500">Role</dt>
              <dd className="font-medium text-slate-900 dark:text-white">{user?.role}</dd>
            </div>
            <div>
              <dt className="text-xs text-slate-500">Status</dt>
              <dd className="font-medium text-emerald-600">
                {user?.is_active ? "Active" : "Inactive"}
              </dd>
            </div>
          </dl>
        </section>

        <section className="flex items-center justify-between rounded-2xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900">
          <div>
            <h2 className="text-base font-semibold text-slate-900 dark:text-white">Theme</h2>
            <p className="text-xs text-slate-500">Toggle light or dark workspace appearance.</p>
          </div>
          <Button variant="secondary" onClick={toggleDarkMode}>
            {darkMode ? "Switch to Light Mode" : "Switch to Dark Mode"}
          </Button>
        </section>
      </div>
    </PageWrapper>
  );
};
