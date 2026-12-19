import React, { useCallback, useEffect, useState } from "react";
import { PageWrapper } from "../components/layout/PageWrapper";
import { KPIWidget } from "../components/dashboard/KPIWidget";
import { DeptChart } from "../components/dashboard/DeptChart";
import { Button } from "../components/ui/Button";
import { Spinner } from "../components/ui/Spinner";
import { analyticsApi } from "../services/api";
import type { AnalyticsOverview, DepartmentStats, LeaveUtilisation } from "../types";

export const Analytics: React.FC = () => {
  const [period, setPeriod] = useState(() => new Date().toISOString().slice(0, 7));
  const [overview, setOverview] = useState<AnalyticsOverview | null>(null);
  const [departments, setDepartments] = useState<DepartmentStats[]>([]);
  const [utilisation, setUtilisation] = useState<LeaveUtilisation | null>(null);
  const [loading, setLoading] = useState(true);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const [ov, depts, util] = await Promise.all([
        analyticsApi.overview(),
        analyticsApi.departments(),
        analyticsApi.leaveUtilisation(period),
      ]);
      setOverview(ov);
      setDepartments(depts);
      setUtilisation(util);
    } finally {
      setLoading(false);
    }
  }, [period]);

  useEffect(() => {
    void load();
  }, [load]);

  return (
    <PageWrapper title="Workforce & Leave Analytics">
      <div className="mb-4 flex items-center gap-3">
        <input
          type="month"
          value={period}
          onChange={(e) => setPeriod(e.target.value)}
          className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-900"
        />
        <Button variant="secondary" size="sm" onClick={() => void load()}>
          Apply Period
        </Button>
      </div>

      {loading ? (
        <Spinner label="Computing analytics..." />
      ) : (
        <div className="space-y-6">
          {overview && utilisation && (
            <div className="grid gap-4 sm:grid-cols-4">
              <KPIWidget label="Active Staff" value={overview.active_employees} />
              <KPIWidget label={`Requests (${utilisation.period})`} value={utilisation.total_requests} />
              <KPIWidget label="Approved Days" value={utilisation.approved_days} />
              <KPIWidget label="Pending Approvals" value={utilisation.pending_requests} />
            </div>
          )}
          <DeptChart departments={departments} />
        </div>
      )}
    </PageWrapper>
  );
};
