import React, { useEffect, useState } from "react";
import { CalendarClock, PlaneTakeoff, Users } from "lucide-react";
import { PageWrapper } from "../components/layout/PageWrapper";
import { KPIWidget } from "../components/dashboard/KPIWidget";
import { DeptChart } from "../components/dashboard/DeptChart";
import { TrendChart } from "../components/dashboard/TrendChart";
import { Spinner } from "../components/ui/Spinner";
import { analyticsApi } from "../services/api";
import type { AnalyticsOverview, DepartmentStats, JoiningTrendPoint } from "../types";

export const Dashboard: React.FC = () => {
  const [overview, setOverview] = useState<AnalyticsOverview | null>(null);
  const [departments, setDepartments] = useState<DepartmentStats[]>([]);
  const [trends, setTrends] = useState<JoiningTrendPoint[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([
      analyticsApi.overview(),
      analyticsApi.departments(),
      analyticsApi.joiningTrends(),
    ])
      .then(([ov, depts, tr]) => {
        setOverview(ov);
        setDepartments(depts);
        setTrends(tr);
      })
      .finally(() => setLoading(false));
  }, []);

  return (
    <PageWrapper title="HR Dashboard">
      {loading ? (
        <Spinner label="Loading HR metrics..." />
      ) : overview ? (
        <div className="space-y-6">
          <div className="grid gap-4 sm:grid-cols-3">
            <KPIWidget
              label="Total Employees"
              value={overview.total_employees}
              sublabel={`${overview.active_employees} active across ${overview.department_count} departments`}
              icon={<Users className="h-5 w-5" />}
            />
            <KPIWidget
              label="Currently On Leave"
              value={overview.on_leave_employees}
              sublabel="Employees with ON_LEAVE status"
              icon={<PlaneTakeoff className="h-5 w-5" />}
            />
            <KPIWidget
              label="Pending Approvals"
              value={overview.pending_leave_approvals}
              sublabel="Leave requests awaiting HR review"
              icon={<CalendarClock className="h-5 w-5" />}
            />
          </div>

          <div className="grid gap-6 lg:grid-cols-2">
            <DeptChart departments={departments} />
            <TrendChart trends={trends} />
          </div>
        </div>
      ) : (
        <p className="text-sm text-slate-500">Unable to load dashboard analytics.</p>
      )}
    </PageWrapper>
  );
};
