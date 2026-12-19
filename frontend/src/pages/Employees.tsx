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
import type { Employee, EmployeeCreateInput } from "../types";

export const Employees: React.FC = () => {
  const { hasMinRole } = useAuth();
  const {
    employees,
    departments,
    total,
    loading,
    fetchAll,
    addEmployee,
    updateEmployee,
    removeEmployee,
  } = useEmployees();
  const [query, setQuery] = useState("");
  const [deptFilter, setDeptFilter] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [modalOpen, setModalOpen] = useState(false);
  const [editing, setEditing] = useState<Employee | null>(null);
  const [toast, setToast] = useState<{ message: string; type: "success" | "error" } | null>(null);

  const canManage = hasMinRole("HR_MANAGER");

  const applyFilters = (qVal: string, dVal: string, sVal: string) => {
    void fetchAll({
      q: qVal || undefined,
      department: dVal || undefined,
      status: sVal || undefined,
    });
  };

  const handleSave = async (payload: EmployeeCreateInput) => {
    try {
      if (editing) {
        await updateEmployee(editing.emp_id, {
          full_name: payload.full_name,
          email: payload.email,
          department_id: payload.department_id,
          designation: payload.designation,
          joining_date: payload.joining_date,
        });
        setToast({ message: `Updated ${editing.emp_id}.`, type: "success" });
      } else {
        await addEmployee(payload);
        setToast({ message: `Created ${payload.emp_id}.`, type: "success" });
      }
      setModalOpen(false);
      setEditing(null);
    } catch {
      setToast({ message: "Failed to save employee.", type: "error" });
    }
  };

  const handleDelete = async (empId: string) => {
    try {
      await removeEmployee(empId);
      setToast({ message: `${empId} marked TERMINATED.`, type: "success" });
    } catch {
      setToast({ message: "Failed to deactivate employee.", type: "error" });
    }
  };

  return (
    <PageWrapper title={`Employees (${total})`}>
      <div className="space-y-4">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
          <SearchBar
            value={query}
            onChange={(v) => {
              setQuery(v);
              applyFilters(v, deptFilter, statusFilter);
            }}
          />
          <select
            value={deptFilter}
            onChange={(e) => {
              setDeptFilter(e.target.value);
              applyFilters(query, e.target.value, statusFilter);
            }}
            className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-900"
          >
            <option value="">All Departments</option>
            {departments.map((d) => (
              <option key={d.id} value={d.name}>
                {d.name}
              </option>
            ))}
          </select>
          <select
            value={statusFilter}
            onChange={(e) => {
              setStatusFilter(e.target.value);
              applyFilters(query, deptFilter, e.target.value);
            }}
            className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-900"
          >
            <option value="">All Statuses</option>
            <option value="ACTIVE">ACTIVE</option>
            <option value="ON_LEAVE">ON_LEAVE</option>
            <option value="TERMINATED">TERMINATED</option>
          </select>
          {canManage && (
            <Button
              onClick={() => {
                setEditing(null);
                setModalOpen(true);
              }}
            >
              <Plus className="h-4 w-4" />
              Add Employee
            </Button>
          )}
        </div>

        {loading ? (
          <Spinner label="Loading employees..." />
        ) : (
          <EmployeeTable
            employees={employees}
            canManage={canManage}
            onEdit={(emp) => {
              setEditing(emp);
              setModalOpen(true);
            }}
            onDelete={(empId) => void handleDelete(empId)}
          />
        )}
      </div>

      <Modal
        open={modalOpen}
        title={editing ? `Edit ${editing.emp_id}` : "Create Employee"}
        onClose={() => {
          setModalOpen(false);
          setEditing(null);
        }}
      >
        <EmployeeForm
          departments={departments}
          initial={editing}
          onSubmit={handleSave}
          onCancel={() => {
            setModalOpen(false);
            setEditing(null);
          }}
        />
      </Modal>

      {toast && <Toast message={toast.message} type={toast.type} onClose={() => setToast(null)} />}
    </PageWrapper>
  );
};
