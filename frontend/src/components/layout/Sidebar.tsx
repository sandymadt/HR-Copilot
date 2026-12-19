import React from "react";
import { NavLink } from "react-router-dom";
import {
  BarChart3,
  BookOpen,
  Bot,
  CalendarDays,
  CheckSquare,
  LayoutDashboard,
  ShieldCheck,
  UserCircle2,
  Users,
} from "lucide-react";
import { useAuth } from "../../hooks/useAuth";
import type { Role } from "../../types";

interface NavItem {
  to: string;
  label: string;
  icon: React.ComponentType<{ className?: string }>;
  minRole: Role;
}

const navItems: NavItem[] = [
  { to: "/", label: "Dashboard", icon: LayoutDashboard, minRole: "HR_EXECUTIVE" },
  { to: "/chat", label: "AI Chat", icon: Bot, minRole: "EMPLOYEE" },
  { to: "/employees", label: "Employees", icon: Users, minRole: "HR_EXECUTIVE" },
  { to: "/leaves", label: "Leaves & PTO", icon: CalendarDays, minRole: "EMPLOYEE" },
  { to: "/onboarding", label: "Onboarding", icon: CheckSquare, minRole: "EMPLOYEE" },
  { to: "/policies", label: "Policy Library", icon: BookOpen, minRole: "EMPLOYEE" },
  { to: "/analytics", label: "Analytics", icon: BarChart3, minRole: "HR_EXECUTIVE" },
  { to: "/profile", label: "Profile", icon: UserCircle2, minRole: "EMPLOYEE" },
  { to: "/admin", label: "Admin Settings", icon: ShieldCheck, minRole: "ADMIN" },
];

export const Sidebar: React.FC = () => {
  const { hasMinRole } = useAuth();

  return (
    <aside className="hidden w-64 shrink-0 border-r border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900 md:flex md:flex-col">
      <div className="flex h-16 items-center gap-2.5 border-b border-slate-200 px-6 dark:border-slate-800">
        <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-brand-600 font-bold text-white shadow-sm">
          HR
        </div>
        <div>
          <span className="block text-base font-bold tracking-tight text-slate-900 dark:text-white">
            HR Copilot
          </span>
          <span className="block text-[11px] text-slate-500 dark:text-slate-400">
            Enterprise People AI
          </span>
        </div>
      </div>

      <nav className="flex-1 space-y-1 p-3">
        {navItems
          .filter((item) => hasMinRole(item.minRole))
          .map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              end={to === "/"}
              className={({ isActive }) =>
                `flex items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm font-medium transition ${
                  isActive
                    ? "bg-brand-50 text-brand-700 dark:bg-brand-900/30 dark:text-brand-100"
                    : "text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800"
                }`
              }
            >
              <Icon className="h-4 w-4" />
              <span>{label}</span>
            </NavLink>
          ))}
      </nav>
    </aside>
  );
};
