import React, { useCallback, useEffect, useState } from "react";
import { CheckCircle2, Circle, Clock } from "lucide-react";
import { PageWrapper } from "../components/layout/PageWrapper";
import { Spinner } from "../components/ui/Spinner";
import { onboardingApi } from "../services/api";
import type { OnboardingTask } from "../types";

export const Onboarding: React.FC = () => {
  const [tasks, setTasks] = useState<OnboardingTask[]>([]);
  const [loading, setLoading] = useState(true);

  const loadTasks = useCallback(async () => {
    setLoading(true);
    try {
      const list = await onboardingApi.list();
      setTasks(list);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadTasks();
  }, [loadTasks]);

  const toggleStatus = async (task: OnboardingTask) => {
    const next: Record<OnboardingTask["status"], OnboardingTask["status"]> = {
      pending: "in_progress",
      in_progress: "completed",
      completed: "pending",
    };
    await onboardingApi.updateStatus(task.id, next[task.status]);
    await loadTasks();
  };

  return (
    <PageWrapper title="New Hire Onboarding Checklists">
      {loading ? (
        <Spinner label="Loading onboarding checklists..." />
      ) : (
        <div className="space-y-3">
          {tasks.map((task) => (
            <div
              key={task.id}
              className="flex items-center justify-between rounded-2xl border border-slate-200 bg-white p-4 shadow-sm dark:border-slate-800 dark:bg-slate-900"
            >
              <div className="flex items-start gap-3">
                <button
                  onClick={() => void toggleStatus(task)}
                  className="mt-0.5 text-brand-600 hover:opacity-80"
                  title="Cycle task status"
                >
                  {task.status === "completed" ? (
                    <CheckCircle2 className="h-5 w-5 text-emerald-600" />
                  ) : task.status === "in_progress" ? (
                    <Clock className="h-5 w-5 text-amber-500" />
                  ) : (
                    <Circle className="h-5 w-5 text-slate-400" />
                  )}
                </button>
                <div>
                  <div className="font-medium text-slate-900 dark:text-white">{task.title}</div>
                  <div className="mt-0.5 text-xs text-slate-500">
                    Employee #{task.employee_id} · Category: {task.category} · Owner:{" "}
                    {task.assigned_to || "HR"} · Due: {task.due_date || "TBD"}
                  </div>
                </div>
              </div>
              <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-medium capitalize text-slate-700 dark:bg-slate-800 dark:text-slate-300">
                {task.status.replace("_", " ")}
              </span>
            </div>
          ))}
          {tasks.length === 0 && (
            <div className="rounded-2xl border border-dashed border-slate-300 p-8 text-center text-sm text-slate-500">
              No onboarding tasks found.
            </div>
          )}
        </div>
      )}
    </PageWrapper>
  );
};
