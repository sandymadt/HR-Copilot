import React, { useState } from "react";
import { Plus } from "lucide-react";
import { PageWrapper } from "../components/layout/PageWrapper";
import { SearchBar } from "../components/employees/SearchBar";
import { EmployeeTable } from "../components/employees/EmployeeTable";
import { EmployeeForm } from "../components/employees/EmployeeForm";
import { Button } from "../components/ui/Button";
import { Modal } from "../components/ui/Modal";
import { Spinner } from "../components/ui/Spinner";
import { Toast } from "../components/ui/Toast";
import { useAuth } from "../hooks/useAuth";
import { useEmployees } from "../hooks/useEmployees";
import type { EmployeeCreateInput } from "../types";

export const Employees: React.FC = () => {
  const { user } = useAuth();
  const { employees, departments, total, loading, fetchAll, addEmployee, removeEmployee } =
    useEmployees();
  const [query, setQuery] = useState("");
  const [deptFilter, setDeptFilter] = useState<string>("");
  const [modalOpen, setModalOpen] = useState(false);
  const [toast, setToast] = useState<{ message: string; type: "success" | "error" } | null>(null);

  const canManage = user?.role === "admin" || user?.role === "hr_manager";

  const handleSearch = (nextQuery: string) => {
    setQuery(nextQuery);
    void fetchAll({
      q: nextQuery || undefined,
      department_id: deptFilter ? Number(deptFilter) : undefined,
    });
  };

  const handleDeptChange = (nextDept: string) => {
    setDeptFilter(nextDept);
    void fetchAll({
      q: query || undefined,
      department_id: nextDept ? Number(nextDept) : undefined,
    });
  };

  const handleCreate = async (payload: EmployeeCreateInput) => {
    try {
      await addEmployee(payload);
      setModalOpen(false);
      setToast({ message: "Employee created with default onboarding checklist.", type: "success" });
    } catch {
      setToast({ message: "Failed to create employee.", type: "error" });
    }
  };

  const handleDelete = async (id: number) => {
    try {
      await removeEmployee(id);
      setToast({ message: "Employee removed.", type: "success" });
    } catch {
      setToast({ message: "Failed to delete employee.", type: "error" });
    }
  };

  return (
    <PageWrapper title={`Employee Directory (${total})`}>
      <div className="space-y-4">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
          <SearchBar value={query} onChange={handleSearch} />
          <select
            value={deptFilter}
            onChange={(e) => handleDeptChange(e.target.value)}
            className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-900"
          >
            <option value="">All Departments</option>
            {departments.map((d) => (
              <option key={d.id} value={d.id}>
                {d.name}
              </option>
            ))}
          </select>
          {canManage && (
            <Button onClick={() => setModalOpen(true)}>
              <Plus className="h-4 w-4" />
              Add Employee
            </Button>
          )}
        </div>

        {loading ? (
          <Spinner label="Loading employees..." />
        ) : (
          <EmployeeTable employees={employees} canManage={canManage} onDelete={handleDelete} />
        )}
      </div>

      <Modal open={modalOpen} title="Add New Employee" onClose={() => setModalOpen(false)}>
        <EmployeeForm
          departments={departments}
          onSubmit={handleCreate}
          onCancel={() => setModalOpen(false)}
        />
      </Modal>

      {toast && <Toast message={toast.message} type={toast.type} onClose={() => setToast(null)} />}
    </PageWrapper>
  );
};
