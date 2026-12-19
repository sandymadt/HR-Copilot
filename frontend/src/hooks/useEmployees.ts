import { useCallback, useEffect, useState } from "react";
import { employeesApi } from "../services/api";
import type { Department, Employee, EmployeeCreateInput } from "../types";

export const useEmployees = (enabled = true) => {
  const [employees, setEmployees] = useState<Employee[]>([]);
  const [departments, setDepartments] = useState<Department[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(enabled);
  const [error, setError] = useState<string | null>(null);

  const fetchAll = useCallback(
    async (filters?: {
      department?: string;
      designation?: string;
      status?: string;
      q?: string;
    }) => {
      if (!enabled) return;
      setLoading(true);
      setError(null);
      try {
        const [empRes, deptRes] = await Promise.all([
          employeesApi.list(filters),
          employeesApi.listDepartments(),
        ]);
        setEmployees(empRes.items);
        setTotal(empRes.total);
        setDepartments(deptRes);
      } catch (err: unknown) {
        setError(err instanceof Error ? err.message : "Failed to load employees.");
      } finally {
        setLoading(false);
      }
    },
    [enabled]
  );

  useEffect(() => {
    void fetchAll();
  }, [fetchAll]);

  const addEmployee = async (payload: EmployeeCreateInput) => {
    await employeesApi.create(payload);
    await fetchAll();
  };

  const updateEmployee = async (
    empId: string,
    payload: Partial<EmployeeCreateInput> & { status?: string }
  ) => {
    await employeesApi.update(empId, payload);
    await fetchAll();
  };

  const removeEmployee = async (empId: string) => {
    await employeesApi.remove(empId);
    await fetchAll();
  };

  return {
    employees,
    departments,
    total,
    loading,
    error,
    fetchAll,
    addEmployee,
    updateEmployee,
    removeEmployee,
  };
};
