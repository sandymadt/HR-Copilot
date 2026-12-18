import React, { useEffect, useState } from "react";
import { RefreshCw } from "lucide-react";
import { PageWrapper } from "../components/layout/PageWrapper";
import { KPIWidget } from "../components/dashboard/KPIWidget";
import { DeptChart } from "../components/dashboard/DeptChart";
import { TrendChart } from "../components/dashboard/TrendChart";
import { Button } from "../components/ui/Button";
import { Spinner } from "../components/ui/Spinner";
import { analyticsApi } from "../services/api";
import type { AnalyticsOverview } from "../types";

export const Analytics: React.FC = () => {
  const [data, setData] = useState<AnalyticsOverview | null>(null);
  const [loading, setLoading] = useState(true);

  const load = async (refresh = false) => {
    setLoading(true);
    try {
      const res = await analyticsApi.overview(refresh);
      setData(res);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load(false);
  }, []);

  return (
    <PageWrapper title="Workforce Analytics">
      <div className="mb-4 flex justify-end">
        <Button variant="secondary" size="sm" onClick={() => void load(true)}>
          <RefreshCw className="h-3.5 w-3.5" />
          Refresh Metrics
        </Button>
      </div>

      {loading ? (
        <Spinner label="Computing analytics..." />
      ) : data ? (
        <div className="space-y-6">
          <div className="grid gap-4 sm:grid-cols-3">
            <KPIWidget label="Average Tenure" value={`${data.metrics.average_tenure_months} mo`} />
            <KPIWidget label="New Hires (30d)" value={data.metrics.new_hires_last_30_days} />
            <KPIWidget
              label="Onboarding Completion"
              value={`${data.metrics.onboarding_completion_rate}%`}
            />
          </div>

          <div className="grid gap-6 lg:grid-cols-2">
            <DeptChart departments={data.departments} />
            <TrendChart trends={data.leave_trends} />
          </div>
        </div>
      ) : (
        <p className="text-sm text-slate-500">No analytics data available.</p>
      )}
    </PageWrapper>
  );
};
