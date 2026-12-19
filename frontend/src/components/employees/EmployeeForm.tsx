import React, { useState } from "react";
import type { Department, Employee, EmployeeCreateInput } from "../../types";
import { Button } from "../ui/Button";

interface EmployeeFormProps {
  departments: Department[];
  initial?: Employee | null;
  onSubmit: (payload: EmployeeCreateInput) => Promise<void>;
  onCancel: () => void;
}

export const EmployeeForm: React.FC<EmployeeFormProps> = ({
  departments,
  initial,
  onSubmit,
  onCancel,
}) => {
  const [form, setForm] = useState<EmployeeCreateInput>({
    emp_id: initial?.emp_id || `EMP${Math.floor(100 + Math.random() * 900)}`,
    full_name: initial?.full_name || "",
    email: initial?.email || "",
    department_id: initial?.department_id || departments[0]?.id || "",
    designation: initial?.designation || "",
    joining_date: initial?.joining_date || new Date().toISOString().slice(0, 10),
  });
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      await onSubmit(form);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-3">
      <div className="grid grid-cols-2 gap-3">
        <input
          required
          disabled={Boolean(initial)}
          placeholder="Emp ID (e.g. EMP042)"
          value={form.emp_id}
          onChange={(e) => setForm({ ...form, emp_id: e.target.value })}
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm disabled:opacity-60 dark:border-slate-700 dark:bg-slate-800"
        />
        <input
          required
          placeholder="Full name"
          value={form.full_name}
          onChange={(e) => setForm({ ...form, full_name: e.target.value })}
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
        />
      </div>
      <input
        required
        type="email"
        placeholder="Work email"
        value={form.email}
        onChange={(e) => setForm({ ...form, email: e.target.value })}
        className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
      />
      <div className="grid grid-cols-2 gap-3">
        <input
          required
          placeholder="Designation"
          value={form.designation}
          onChange={(e) => setForm({ ...form, designation: e.target.value })}
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
        />
        <select
          required
          value={form.department_id}
          onChange={(e) => setForm({ ...form, department_id: e.target.value })}
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
        >
          {departments.map((d) => (
            <option key={d.id} value={d.id}>
              {d.name}
            </option>
          ))}
        </select>
      </div>
      <input
        required
        type="date"
        value={form.joining_date}
        onChange={(e) => setForm({ ...form, joining_date: e.target.value })}
        className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
      />
      <div className="flex justify-end gap-2 pt-2">
        <Button type="button" variant="secondary" onClick={onCancel}>
          Cancel
        </Button>
        <Button type="submit" disabled={submitting}>
          {submitting ? "Saving..." : initial ? "Update Employee" : "Create Employee"}
        </Button>
      </div>
    </form>
  );
};
