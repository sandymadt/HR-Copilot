import React, { useState } from "react";
import { Button } from "../ui/Button";

interface LeaveFormProps {
  onSubmit: (payload: {
    leave_type: string;
    start_date: string;
    end_date: string;
    reason?: string;
  }) => Promise<void>;
}

export const LeaveForm: React.FC<LeaveFormProps> = ({ onSubmit }) => {
  const today = new Date().toISOString().slice(0, 10);
  const [leaveType, setLeaveType] = useState("annual");
  const [startDate, setStartDate] = useState(today);
  const [endDate, setEndDate] = useState(today);
  const [reason, setReason] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      await onSubmit({
        leave_type: leaveType,
        start_date: startDate,
        end_date: endDate,
        reason,
      });
      setReason("");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <form
      onSubmit={handleSubmit}
      className="space-y-3 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900"
    >
      <h3 className="text-base font-semibold text-slate-900 dark:text-white">
        Request Time Off
      </h3>
      <div className="grid gap-3 md:grid-cols-3">
        <select
          value={leaveType}
          onChange={(e) => setLeaveType(e.target.value)}
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
        >
          <option value="annual">Annual Leave</option>
          <option value="sick">Sick Leave</option>
          <option value="parental">Parental Leave</option>
          <option value="unpaid">Unpaid Leave</option>
        </select>
        <input
          type="date"
          required
          value={startDate}
          onChange={(e) => setStartDate(e.target.value)}
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
        />
        <input
          type="date"
          required
          value={endDate}
          onChange={(e) => setEndDate(e.target.value)}
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
        />
      </div>
      <textarea
        rows={2}
        placeholder="Reason (optional)"
        value={reason}
        onChange={(e) => setReason(e.target.value)}
        className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
      />
      <Button type="submit" disabled={submitting}>
        {submitting ? "Submitting..." : "Submit Leave Request"}
      </Button>
    </form>
  );
};
