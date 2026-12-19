import React, { useCallback, useEffect, useState } from "react";
import { CheckCircle2, Circle, Plus } from "lucide-react";
import { PageWrapper } from "../components/layout/PageWrapper";
import { Button } from "../components/ui/Button";
import { Spinner } from "../components/ui/Spinner";
import { useAuth } from "../hooks/useAuth";
import { onboardingApi } from "../services/api";
import type { OnboardingChecklist } from "../types";

export const Onboarding: React.FC = () => {
  const { hasMinRole } = useAuth();
  const canEdit = hasMinRole("HR_EXECUTIVE");

  const [empId, setEmpId] = useState("EMP024");
  const [checklist, setChecklist] = useState<OnboardingChecklist | null>(null);
  const [taskName, setTaskName] = useState("");
  const [category, setCategory] = useState<"DOCUMENTS" | "EQUIPMENT" | "TRAINING" | "ACCESS">(
    "DOCUMENTS"
  );
  const [loading, setLoading] = useState(true);

  const loadChecklist = useCallback(async () => {
    setLoading(true);
    try {
      setChecklist(await onboardingApi.getChecklist(empId));
    } catch {
      setChecklist(null);
    } finally {
      setLoading(false);
    }
  }, [empId]);

  useEffect(() => {
    void loadChecklist();
  }, [loadChecklist]);

  const handleAddTask = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!taskName.trim()) return;
    await onboardingApi.addTask(empId, { task_name: taskName.trim(), category });
    setTaskName("");
    await loadChecklist();
  };

  const handleComplete = async (taskId: string) => {
    await onboardingApi.completeTask(taskId);
    await loadChecklist();
  };

  return (
    <PageWrapper title="Onboarding Checklists">
      <div className="space-y-6">
        <div className="flex items-center gap-3">
          <input
            value={empId}
            onChange={(e) => setEmpId(e.target.value.toUpperCase())}
            placeholder="Employee ID (e.g. EMP024)"
            className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-900"
          />
          <Button variant="secondary" size="sm" onClick={() => void loadChecklist()}>
            Load Checklist
          </Button>
        </div>

        {loading ? (
          <Spinner label="Loading onboarding checklist..." />
        ) : checklist ? (
          <div className="space-y-4">
            <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900">
              <div className="flex items-center justify-between">
                <div>
                  <h2 className="text-base font-semibold text-slate-900 dark:text-white">
                    {checklist.employee_name} ({checklist.emp_id})
                  </h2>
                  <p className="text-xs text-slate-500">
                    {checklist.completed} of {checklist.total} tasks completed
                  </p>
                </div>
                <span className="text-2xl font-bold text-brand-600">
                  {checklist.completion_pct}%
                </span>
              </div>
              <div className="mt-3 h-2.5 w-full overflow-hidden rounded-full bg-slate-100 dark:bg-slate-800">
                <div
                  className="h-full rounded-full bg-brand-600 transition-all"
                  style={{ width: `${checklist.completion_pct}%` }}
                />
              </div>
            </div>

            {canEdit && (
              <form
                onSubmit={handleAddTask}
                className="flex flex-col gap-2 rounded-2xl border border-slate-200 bg-white p-4 sm:flex-row dark:border-slate-800 dark:bg-slate-900"
              >
                <input
                  required
                  value={taskName}
                  onChange={(e) => setTaskName(e.target.value)}
                  placeholder="New onboarding task..."
                  className="flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
                />
                <select
                  value={category}
                  onChange={(e) =>
                    setCategory(
                      e.target.value as "DOCUMENTS" | "EQUIPMENT" | "TRAINING" | "ACCESS"
                    )
                  }
                  className="rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
                >
                  <option value="DOCUMENTS">DOCUMENTS</option>
                  <option value="EQUIPMENT">EQUIPMENT</option>
                  <option value="ACCESS">ACCESS</option>
                  <option value="TRAINING">TRAINING</option>
                </select>
                <Button type="submit">
                  <Plus className="h-4 w-4" />
                  Add Task
                </Button>
              </form>
            )}

            <div className="space-y-2">
              {checklist.tasks.map((task) => (
                <div
                  key={task.id}
                  className="flex items-center justify-between rounded-2xl border border-slate-200 bg-white p-4 shadow-sm dark:border-slate-800 dark:bg-slate-900"
                >
                  <div className="flex items-center gap-3">
                    {task.completed ? (
                      <CheckCircle2 className="h-5 w-5 text-emerald-600" />
                    ) : (
                      <Circle className="h-5 w-5 text-slate-400" />
                    )}
                    <div>
                      <div className="font-medium text-slate-900 dark:text-white">
                        {task.task_name}
                      </div>
                      <div className="text-xs text-slate-500">
                        {task.category} · Due {task.due_date || "TBD"}
                      </div>
                    </div>
                  </div>
                  {canEdit && !task.completed && (
                    <Button size="sm" onClick={() => void handleComplete(task.id)}>
                      Mark Complete
                    </Button>
                  )}
                </div>
              ))}
            </div>
          </div>
        ) : (
          <p className="text-sm text-slate-500">Employee checklist not found.</p>
        )}
      </div>
    </PageWrapper>
  );
};
