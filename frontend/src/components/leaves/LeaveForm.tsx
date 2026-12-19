import React, { useState } from "react";
import { Button } from "../ui/Button";

interface LeaveFormProps {
  defaultEmpId?: string;
  onSubmit: (payload: {
    employee_id: string;
    leave_type: "CASUAL" | "SICK" | "EARNED";
    start_date: string;
    end_date: string;
    reason?: string;
  }) => Promise<void>;
}

export const LeaveForm: React.FC<LeaveFormProps> = ({ defaultEmpId = "EMP004", onSubmit }) => {
  const today = new Date().toISOString().slice(0, 10);
  const [employeeId, setEmployeeId] = useState(defaultEmpId);
  const [leaveType, setLeaveType] = useState<"CASUAL" | "SICK" | "EARNED">("CASUAL");
  const [startDate, setStartDate] = useState(today);
  const [endDate, setEndDate] = useState(today);
  const [reason, setReason] = useState("");
  const [validationError, setValidationError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (endDate < startDate) {
      setValidationError("End date must be on or after start date.");
      return;
    }
    setValidationError(null);
    setSubmitting(true);
    try {
      await onSubmit({
        employee_id: employeeId.trim().toUpperCase(),
        leave_type: leaveType,
        start_date: startDate,
        end_date: endDate,
        reason: reason || undefined,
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
        Apply for Leave
      </h3>
      <div className="grid gap-3 md:grid-cols-4">
        <input
          required
          placeholder="Employee ID (e.g. EMP004)"
          value={employeeId}
          onChange={(e) => setEmployeeId(e.target.value)}
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
        />
        <select
          value={leaveType}
          onChange={(e) => setLeaveType(e.target.value as "CASUAL" | "SICK" | "EARNED")}
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
        >
          <option value="CASUAL">Casual Leave</option>
          <option value="SICK">Sick Leave</option>
          <option value="EARNED">Earned Leave</option>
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
      {validationError && <p className="text-xs text-rose-600">{validationError}</p>}
      <Button type="submit" disabled={submitting}>
        {submitting ? "Submitting..." : "Submit Leave Request"}
      </Button>
    </form>
  );
};
