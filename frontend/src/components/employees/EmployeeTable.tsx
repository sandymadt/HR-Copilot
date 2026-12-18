import React from "react";
import { Trash2 } from "lucide-react";
import type { Employee } from "../../types";

interface EmployeeTableProps {
  employees: Employee[];
  canManage: boolean;
  onDelete: (id: number) => void;
}

export const EmployeeTable: React.FC<EmployeeTableProps> = ({
  employees,
  canManage,
  onDelete,
}) => {
  const badgeColor: Record<string, string> = {
    active: "bg-emerald-100 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300",
    on_leave: "bg-amber-100 text-amber-700 dark:bg-amber-950 dark:text-amber-300",
    terminated: "bg-rose-100 text-rose-700 dark:bg-rose-950 dark:text-rose-300",
  };

  return (
    <div className="overflow-x-auto rounded-2xl border border-slate-200 bg-white shadow-sm dark:border-slate-800 dark:bg-slate-900">
      <table className="w-full text-left text-sm">
        <thead className="border-b border-slate-200 bg-slate-50 text-xs uppercase text-slate-500 dark:border-slate-800 dark:bg-slate-950 dark:text-slate-400">
          <tr>
            <th className="px-4 py-3">Employee</th>
            <th className="px-4 py-3">Code</th>
            <th className="px-4 py-3">Department</th>
            <th className="px-4 py-3">Title</th>
            <th className="px-4 py-3">Location</th>
            <th className="px-4 py-3">Status</th>
            {canManage && <th className="px-4 py-3 text-right">Actions</th>}
          </tr>
        </thead>
        <tbody className="divide-y divide-slate-200 dark:divide-slate-800">
          {employees.map((emp) => (
            <tr key={emp.id} className="hover:bg-slate-50 dark:hover:bg-slate-800/50">
              <td className="px-4 py-3">
                <div className="font-medium text-slate-900 dark:text-white">
                  {emp.first_name} {emp.last_name}
                </div>
                <div className="text-xs text-slate-500">{emp.email}</div>
              </td>
              <td className="px-4 py-3 font-mono text-xs text-slate-600 dark:text-slate-300">
                {emp.employee_code}
              </td>
              <td className="px-4 py-3 text-slate-700 dark:text-slate-300">
                {emp.department?.name || "—"}
              </td>
              <td className="px-4 py-3 text-slate-700 dark:text-slate-300">{emp.title}</td>
              <td className="px-4 py-3 text-slate-600 dark:text-slate-400">{emp.location}</td>
              <td className="px-4 py-3">
                <span
                  className={`inline-block rounded-full px-2.5 py-0.5 text-xs font-medium capitalize ${
                    badgeColor[emp.status] || "bg-slate-100 text-slate-700"
                  }`}
                >
                  {emp.status.replace("_", " ")}
                </span>
              </td>
              {canManage && (
                <td className="px-4 py-3 text-right">
                  <button
                    onClick={() => onDelete(emp.id)}
                    className="rounded-lg p-1.5 text-slate-400 hover:bg-rose-50 hover:text-rose-600 dark:hover:bg-rose-950"
                    title="Remove employee"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </td>
              )}
            </tr>
          ))}
          {employees.length === 0 && (
            <tr>
              <td colSpan={canManage ? 7 : 6} className="px-4 py-8 text-center text-slate-500">
                No employees found.
              </td>
            </tr>
          )}
        </tbody>
      </table>
    </div>
  );
};
