import React, { useCallback, useEffect, useState } from "react";
import { PageWrapper } from "../components/layout/PageWrapper";
import { BalanceCard } from "../components/leaves/BalanceCard";
import { LeaveForm } from "../components/leaves/LeaveForm";
import { LeaveTimeline } from "../components/leaves/LeaveTimeline";
import { Button } from "../components/ui/Button";
import { Spinner } from "../components/ui/Spinner";
import { Toast } from "../components/ui/Toast";
import { useAuth } from "../hooks/useAuth";
import { leavesApi } from "../services/api";
import type { LeaveBalance, LeaveRequest } from "../types";

export const Leaves: React.FC = () => {
  const { hasMinRole } = useAuth();
  const [empLookup, setEmpLookup] = useState("EMP004");
  const [balance, setBalance] = useState<LeaveBalance | null>(null);
  const [requests, setRequests] = useState<LeaveRequest[]>([]);
  const [statusFilter, setStatusFilter] = useState("");
  const [loading, setLoading] = useState(true);
  const [toast, setToast] = useState<{ message: string; type: "success" | "error" } | null>(null);

  const canApprove = hasMinRole("HR_MANAGER");

  const loadData = useCallback(async () => {
    setLoading(true);
    try {
      const [reqs, bal] = await Promise.all([
        leavesApi.list({ status: statusFilter || undefined }),
        leavesApi.balance(empLookup).catch(() => null),
      ]);
      setRequests(reqs);
      setBalance(bal);
    } finally {
      setLoading(false);
    }
  }, [empLookup, statusFilter]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  const handleApply = async (payload: {
    employee_id: string;
    leave_type: "CASUAL" | "SICK" | "EARNED";
    start_date: string;
    end_date: string;
    reason?: string;
  }) => {
    try {
      await leavesApi.apply(payload);
      setToast({ message: "Leave request submitted.", type: "success" });
      await loadData();
    } catch {
      setToast({ message: "Leave request rejected by validation rules.", type: "error" });
    }
  };

  const handleAction = async (id: string, action: "approve" | "reject" | "cancel") => {
    try {
      if (action === "approve") await leavesApi.approve(id);
      else if (action === "reject") await leavesApi.reject(id);
      else await leavesApi.cancel(id);
      setToast({ message: `Leave request ${action}d.`, type: "success" });
      await loadData();
    } catch {
      setToast({ message: `Could not ${action} leave request.`, type: "error" });
    }
  };

  return (
    <PageWrapper title="Leave Management">
      <div className="space-y-6">
        <div className="flex flex-wrap items-center gap-3">
          <input
            value={empLookup}
            onChange={(e) => setEmpLookup(e.target.value.toUpperCase())}
            placeholder="Emp ID (e.g. EMP004)"
            className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-900"
          />
          <Button variant="secondary" size="sm" onClick={() => void loadData()}>
            Load Balance
          </Button>
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-900"
          >
            <option value="">All Statuses</option>
            <option value="PENDING">PENDING</option>
            <option value="APPROVED">APPROVED</option>
            <option value="REJECTED">REJECTED</option>
            <option value="CANCELLED">CANCELLED</option>
          </select>
        </div>

        {loading ? (
          <Spinner label="Loading leave data..." />
        ) : (
          <>
            {balance && <BalanceCard balance={balance} />}
            <LeaveForm defaultEmpId={empLookup} onSubmit={handleApply} />
            <div>
              <h3 className="mb-3 text-base font-semibold text-slate-900 dark:text-white">
                Leave History & Approvals Queue
              </h3>
              <LeaveTimeline
                requests={requests}
                canApprove={canApprove}
                onApprove={(id) => void handleAction(id, "approve")}
                onReject={(id) => void handleAction(id, "reject")}
                onCancel={(id) => void handleAction(id, "cancel")}
              />
            </div>
          </>
        )}
      </div>
      {toast && <Toast message={toast.message} type={toast.type} onClose={() => setToast(null)} />}
    </PageWrapper>
  );
};
