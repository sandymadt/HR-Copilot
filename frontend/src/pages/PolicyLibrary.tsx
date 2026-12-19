import React, { useCallback, useEffect, useState } from "react";
import { BookOpen, Search, Upload } from "lucide-react";
import { PageWrapper } from "../components/layout/PageWrapper";
import { Button } from "../components/ui/Button";
import { Spinner } from "../components/ui/Spinner";
import { Toast } from "../components/ui/Toast";
import { useAuth } from "../hooks/useAuth";
import { policiesApi } from "../services/api";
import type { HRPolicy, PolicyAnswer } from "../types";

export const PolicyLibrary: React.FC = () => {
  const { hasMinRole } = useAuth();
  const canUpload = hasMinRole("HR_MANAGER");

  const [policies, setPolicies] = useState<HRPolicy[]>([]);
  const [question, setQuestion] = useState("");
  const [answer, setAnswer] = useState<PolicyAnswer | null>(null);
  const [title, setTitle] = useState("");
  const [category, setCategory] = useState("Leave");
  const [file, setFile] = useState<File | null>(null);
  const [loading, setLoading] = useState(true);
  const [toast, setToast] = useState<{ message: string; type: "success" | "error" } | null>(null);

  const loadPolicies = useCallback(async () => {
    setLoading(true);
    try {
      setPolicies(await policiesApi.list());
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadPolicies();
  }, [loadPolicies]);

  const handleAsk = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!question.trim()) return;
    const res = await policiesApi.ask(question.trim());
    setAnswer(res);
  };

  const handleUpload = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file || !title.trim()) return;
    try {
      await policiesApi.upload(title.trim(), category.trim(), file);
      setTitle("");
      setFile(null);
      setToast({ message: "Policy uploaded, chunked, and indexed.", type: "success" });
      await loadPolicies();
    } catch {
      setToast({ message: "Policy upload failed.", type: "error" });
    }
  };

  return (
    <PageWrapper title="Policy Library (RAG)">
      <div className="space-y-6">
        {/* Ask a Policy Box */}
        <form
          onSubmit={handleAsk}
          className="space-y-3 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900"
        >
          <h3 className="text-base font-semibold text-slate-900 dark:text-white">
            Ask a Policy Question
          </h3>
          <div className="flex gap-2">
            <div className="relative flex-1">
              <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
              <input
                value={question}
                onChange={(e) => setQuestion(e.target.value)}
                placeholder="Ask about leave carryover, parental leave, or reimbursement..."
                className="w-full rounded-xl border border-slate-300 py-2 pl-9 pr-4 text-sm dark:border-slate-700 dark:bg-slate-800"
              />
            </div>
            <Button type="submit">Ask RAG</Button>
          </div>
          {answer && (
            <div className="rounded-xl border border-slate-200 bg-slate-50 p-4 text-sm dark:border-slate-700 dark:bg-slate-950">
              <p className="text-slate-800 dark:text-slate-200">{answer.answer}</p>
              {answer.sources.length > 0 && (
                <div className="mt-3 space-y-2">
                  <div className="text-xs font-semibold uppercase text-slate-500">Sources</div>
                  {answer.sources.map((src) => (
                    <div
                      key={src.policy_id}
                      className="rounded-lg border border-slate-200 bg-white p-2.5 text-xs dark:border-slate-800 dark:bg-slate-900"
                    >
                      <span className="font-semibold">{src.title}</span> ({src.category}) —{" "}
                      <span className="text-slate-600 dark:text-slate-400">{src.snippet}</span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </form>

        {/* Upload Policy Form (HR_MANAGER+) */}
        {canUpload && (
          <form
            onSubmit={handleUpload}
            className="grid gap-3 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm md:grid-cols-4 dark:border-slate-800 dark:bg-slate-900"
          >
            <input
              required
              placeholder="Policy title"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
            />
            <input
              required
              placeholder="Category"
              value={category}
              onChange={(e) => setCategory(e.target.value)}
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
            />
            <input
              required
              type="file"
              accept=".pdf,.txt,.md"
              onChange={(e) => setFile(e.target.files?.[0] ?? null)}
              className="text-xs text-slate-600 dark:text-slate-300"
            />
            <Button type="submit">
              <Upload className="h-4 w-4" />
              Upload Policy
            </Button>
          </form>
        )}

        {loading ? (
          <Spinner label="Loading policies..." />
        ) : (
          <div className="grid gap-4 md:grid-cols-2">
            {policies.map((p) => (
              <article
                key={p.id}
                className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900"
              >
                <span className="inline-flex items-center gap-1.5 rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-medium text-slate-700 dark:bg-slate-800 dark:text-slate-300">
                  <BookOpen className="h-3 w-3" />
                  {p.category}
                </span>
                <h3 className="mt-2 text-base font-semibold text-slate-900 dark:text-white">
                  {p.title}
                </h3>
                <p className="mt-2 line-clamp-4 text-sm text-slate-600 dark:text-slate-300">
                  {p.content}
                </p>
              </article>
            ))}
            {policies.length === 0 && (
              <p className="text-sm text-slate-500">No policy documents uploaded yet.</p>
            )}
          </div>
        )}
      </div>
      {toast && <Toast message={toast.message} type={toast.type} onClose={() => setToast(null)} />}
    </PageWrapper>
  );
};
