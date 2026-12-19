import React from "react";
import type { LeaveRequest } from "../../types";
import { Button } from "../ui/Button";

interface LeaveTimelineProps {
  requests: LeaveRequest[];
  canApprove: boolean;
  onApprove: (id: string) => void;
  onReject: (id: string) => void;
  onCancel: (id: string) => void;
}

export const LeaveTimeline: React.FC<LeaveTimelineProps> = ({
  requests,
  canApprove,
  onApprove,
  onReject,
  onCancel,
}) => {
  const statusStyles: Record<string, string> = {
    PENDING: "bg-amber-100 text-amber-800 dark:bg-amber-950 dark:text-amber-300",
    APPROVED: "bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300",
    REJECTED: "bg-rose-100 text-rose-800 dark:bg-rose-950 dark:text-rose-300",
    CANCELLED: "bg-slate-200 text-slate-700 dark:bg-slate-800 dark:text-slate-300",
  };

  return (
    <div className="space-y-3">
      {requests.map((req) => (
        <div
          key={req.id}
          className="flex flex-col justify-between gap-3 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm sm:flex-row sm:items-center dark:border-slate-800 dark:bg-slate-900"
        >
          <div>
            <div className="flex items-center gap-2">
              <span className="font-semibold text-slate-900 dark:text-white">
                {req.employee_name || req.emp_id || req.employee_id}
              </span>
              <span className="rounded bg-slate-100 px-2 py-0.5 text-xs text-slate-700 dark:bg-slate-800 dark:text-slate-300">
                {req.leave_type}
              </span>
              <span
                className={`rounded-full px-2.5 py-0.5 text-xs font-medium ${
                  statusStyles[req.status] || ""
                }`}
              >
                {req.status}
              </span>
            </div>
            <div className="mt-1 text-sm text-slate-600 dark:text-slate-400">
              {req.start_date} → {req.end_date} ({req.days} day{req.days === 1 ? "" : "s"})
            </div>
            {req.reason && (
              <div className="mt-1 text-xs text-slate-500">Reason: {req.reason}</div>
            )}
          </div>

          {req.status === "PENDING" && (
            <div className="flex gap-2">
              {canApprove && (
                <>
                  <Button size="sm" onClick={() => onApprove(req.id)}>
                    Approve
                  </Button>
                  <Button size="sm" variant="danger" onClick={() => onReject(req.id)}>
                    Reject
                  </Button>
                </>
              )}
              <Button size="sm" variant="secondary" onClick={() => onCancel(req.id)}>
                Cancel
              </Button>
            </div>
          )}
        </div>
      ))}
      {requests.length === 0 && (
        <div className="rounded-2xl border border-dashed border-slate-300 p-8 text-center text-sm text-slate-500 dark:border-slate-700">
          No leave requests to display.
        </div>
      )}
    </div>
  );
};
