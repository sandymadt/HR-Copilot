import { useCallback, useEffect, useState } from "react";
import { employeesApi } from "../services/api";
import type { Department, Employee, EmployeeCreateInput } from "../types";

export const useEmployees = () => {
  const [employees, setEmployees] = useState<Employee[]>([]);
  const [departments, setDepartments] = useState<Department[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchAll = useCallback(
    async (filters?: { q?: string; department_id?: number; status?: string }) => {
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
        const message = err instanceof Error ? err.message : "Failed to load employees.";
        setError(message);
      } finally {
        setLoading(false);
      }
    },
    []
  );

  useEffect(() => {
    void fetchAll();
  }, [fetchAll]);

  const addEmployee = async (payload: EmployeeCreateInput) => {
    await employeesApi.create(payload);
    await fetchAll();
  };

  const removeEmployee = async (id: number) => {
    await employeesApi.remove(id);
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
    removeEmployee,
  };
};
