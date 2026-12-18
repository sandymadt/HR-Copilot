import React, { useCallback, useEffect, useState } from "react";
import { PageWrapper } from "../components/layout/PageWrapper";
import { BalanceCard } from "../components/leaves/BalanceCard";
import { LeaveForm } from "../components/leaves/LeaveForm";
import { LeaveTimeline } from "../components/leaves/LeaveTimeline";
import { Spinner } from "../components/ui/Spinner";
import { Toast } from "../components/ui/Toast";
import { useAuth } from "../hooks/useAuth";
import { leavesApi } from "../services/api";
import type { LeaveBalance, LeaveRequest } from "../types";

export const Leaves: React.FC = () => {
  const { user } = useAuth();
  const [balances, setBalances] = useState<LeaveBalance[]>([]);
  const [requests, setRequests] = useState<LeaveRequest[]>([]);
  const [loading, setLoading] = useState(true);
  const [toast, setToast] = useState<{ message: string; type: "success" | "error" } | null>(null);

  const canApprove =
    user?.role === "admin" || user?.role === "hr_manager" || user?.role === "manager";

  const loadData = useCallback(async () => {
    setLoading(true);
    try {
      const [bal, reqs] = await Promise.all([leavesApi.balances(), leavesApi.list()]);
      setBalances(bal);
      setRequests(reqs);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  const handleApply = async (payload: {
    leave_type: string;
    start_date: string;
    end_date: string;
    reason?: string;
  }) => {
    try {
      await leavesApi.apply(payload);
      setToast({ message: "Leave request submitted.", type: "success" });
      await loadData();
    } catch {
      setToast({ message: "Could not submit leave request.", type: "error" });
    }
  };

  const handleReview = async (id: number, status: "approved" | "rejected") => {
    try {
      await leavesApi.review(id, status);
      setToast({ message: `Leave request ${status}.`, type: "success" });
      await loadData();
    } catch {
      setToast({ message: "Failed to review leave request.", type: "error" });
    }
  };

  return (
    <PageWrapper title="Leaves & PTO Management">
      {loading ? (
        <Spinner label="Loading leave balances and requests..." />
      ) : (
        <div className="space-y-6">
          {balances.length > 0 && (
            <div className="grid gap-4 sm:grid-cols-3">
              {balances.map((b) => (
                <BalanceCard key={b.id} balance={b} />
              ))}
            </div>
          )}

          <LeaveForm onSubmit={handleApply} />

          <div>
            <h3 className="mb-3 text-base font-semibold text-slate-900 dark:text-white">
              Leave Requests
            </h3>
            <LeaveTimeline requests={requests} canApprove={canApprove} onReview={handleReview} />
          </div>
        </div>
      )}

      {toast && <Toast message={toast.message} type={toast.type} onClose={() => setToast(null)} />}
    </PageWrapper>
  );
};
