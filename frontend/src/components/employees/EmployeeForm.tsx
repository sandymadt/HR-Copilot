import React, { useState } from "react";
import type { Department, EmployeeCreateInput } from "../../types";
import { Button } from "../ui/Button";

interface EmployeeFormProps {
  departments: Department[];
  onSubmit: (payload: EmployeeCreateInput) => Promise<void>;
  onCancel: () => void;
}

export const EmployeeForm: React.FC<EmployeeFormProps> = ({
  departments,
  onSubmit,
  onCancel,
}) => {
  const [form, setForm] = useState<EmployeeCreateInput>({
    employee_code: `EMP-${Math.floor(100 + Math.random() * 900)}`,
    first_name: "",
    last_name: "",
    email: "",
    title: "",
    department_id: departments[0]?.id ?? null,
    employment_type: "full_time",
    status: "active",
    hire_date: new Date().toISOString().slice(0, 10),
    salary: 100000,
    location: "Remote",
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
          placeholder="First name"
          value={form.first_name}
          onChange={(e) => setForm({ ...form, first_name: e.target.value })}
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
        />
        <input
          required
          placeholder="Last name"
          value={form.last_name}
          onChange={(e) => setForm({ ...form, last_name: e.target.value })}
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
        />
      </div>
      <div className="grid grid-cols-2 gap-3">
        <input
          required
          type="email"
          placeholder="Work email"
          value={form.email}
          onChange={(e) => setForm({ ...form, email: e.target.value })}
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
        />
        <input
          required
          placeholder="Employee code"
          value={form.employee_code}
          onChange={(e) => setForm({ ...form, employee_code: e.target.value })}
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
        />
      </div>
      <div className="grid grid-cols-2 gap-3">
        <input
          required
          placeholder="Job title"
          value={form.title}
          onChange={(e) => setForm({ ...form, title: e.target.value })}
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
        />
        <select
          value={form.department_id ?? ""}
          onChange={(e) =>
            setForm({
              ...form,
              department_id: e.target.value ? Number(e.target.value) : null,
            })
          }
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
        >
          <option value="">No department</option>
          {departments.map((d) => (
            <option key={d.id} value={d.id}>
              {d.name}
            </option>
          ))}
        </select>
      </div>
      <div className="grid grid-cols-2 gap-3">
        <input
          required
          type="date"
          value={form.hire_date}
          onChange={(e) => setForm({ ...form, hire_date: e.target.value })}
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
        />
        <input
          required
          placeholder="Location"
          value={form.location}
          onChange={(e) => setForm({ ...form, location: e.target.value })}
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
        />
      </div>
      <div className="flex justify-end gap-2 pt-2">
        <Button type="button" variant="secondary" onClick={onCancel}>
          Cancel
        </Button>
        <Button type="submit" disabled={submitting}>
          {submitting ? "Saving..." : "Create Employee"}
        </Button>
      </div>
    </form>
  );
};
