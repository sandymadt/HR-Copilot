import React, { useEffect, useState } from "react";
import { Bot, CalendarClock, CheckCircle2, Users } from "lucide-react";
import { Link } from "react-router-dom";
import { PageWrapper } from "../components/layout/PageWrapper";
import { KPIWidget } from "../components/dashboard/KPIWidget";
import { DeptChart } from "../components/dashboard/DeptChart";
import { TrendChart } from "../components/dashboard/TrendChart";
import { Spinner } from "../components/ui/Spinner";
import { analyticsApi } from "../services/api";
import type { AnalyticsOverview } from "../types";

export const Dashboard: React.FC = () => {
  const [data, setData] = useState<AnalyticsOverview | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    analyticsApi
      .overview()
      .then(setData)
      .finally(() => setLoading(false));
  }, []);

  return (
    <PageWrapper title="Executive Dashboard">
      {loading ? (
        <Spinner label="Loading workforce insights..." />
      ) : data ? (
        <div className="space-y-6">
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <KPIWidget
              label="Total Workforce"
              value={data.metrics.total_employees}
              sublabel={`${data.metrics.active_employees} active · ${data.metrics.on_leave_employees} on leave`}
              icon={<Users className="h-5 w-5" />}
            />
            <KPIWidget
              label="Pending Leaves"
              value={data.metrics.pending_leave_requests}
              sublabel="Awaiting manager review"
              icon={<CalendarClock className="h-5 w-5" />}
            />
            <KPIWidget
              label="Onboarding Rate"
              value={`${data.metrics.onboarding_completion_rate}%`}
              sublabel={`${data.metrics.new_hires_last_30_days} new hires in 30d`}
              icon={<CheckCircle2 className="h-5 w-5" />}
            />
            <div className="flex flex-col justify-between rounded-2xl bg-gradient-to-br from-brand-600 to-brand-900 p-5 text-white shadow-sm">
              <div className="flex items-center justify-between">
                <span className="text-sm font-medium text-blue-100">HR-Copilot AI</span>
                <Bot className="h-5 w-5 text-blue-100" />
              </div>
              <p className="mt-2 text-sm text-blue-50">
                Ask about PTO balances, policy rules, or workforce stats.
              </p>
              <Link
                to="/chat"
                className="mt-3 inline-block rounded-lg bg-white/15 px-3 py-1.5 text-center text-xs font-semibold text-white hover:bg-white/25"
              >
                Open AI Copilot →
              </Link>
            </div>
          </div>

          <div className="grid gap-6 lg:grid-cols-2">
            <DeptChart departments={data.departments} />
            <TrendChart trends={data.leave_trends} />
          </div>
        </div>
      ) : (
        <p className="text-sm text-slate-500">Unable to load dashboard metrics.</p>
      )}
    </PageWrapper>
  );
};
