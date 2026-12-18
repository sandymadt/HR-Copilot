import React, { useCallback, useEffect, useState } from "react";
import { BookOpen, Search } from "lucide-react";
import { PageWrapper } from "../components/layout/PageWrapper";
import { Button } from "../components/ui/Button";
import { Spinner } from "../components/ui/Spinner";
import { policiesApi } from "../services/api";
import type { HRPolicy, PolicySearchResult } from "../types";

export const PolicyLibrary: React.FC = () => {
  const [policies, setPolicies] = useState<HRPolicy[]>([]);
  const [searchResults, setSearchResults] = useState<PolicySearchResult[] | null>(null);
  const [query, setQuery] = useState("");
  const [loading, setLoading] = useState(true);

  const loadPolicies = useCallback(async () => {
    setLoading(true);
    try {
      const list = await policiesApi.list();
      setPolicies(list);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadPolicies();
  }, [loadPolicies]);

  const handleSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!query.trim()) {
      setSearchResults(null);
      return;
    }
    const res = await policiesApi.search(query.trim());
    setSearchResults(res);
  };

  return (
    <PageWrapper title="HR Policy Library & RAG Search">
      <div className="space-y-6">
        <form onSubmit={handleSearch} className="flex gap-2">
          <div className="relative flex-1">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
            <input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search handbook policies (e.g., remote work stipend, parental leave, PTO carryover)..."
              className="w-full rounded-xl border border-slate-300 bg-white py-2.5 pl-9 pr-4 text-sm dark:border-slate-700 dark:bg-slate-900"
            />
          </div>
          <Button type="submit">Search RAG</Button>
          {searchResults && (
            <Button
              type="button"
              variant="secondary"
              onClick={() => {
                setQuery("");
                setSearchResults(null);
              }}
            >
              Reset
            </Button>
          )}
        </form>

        {loading ? (
          <Spinner label="Loading HR policy handbook..." />
        ) : searchResults ? (
          <div className="space-y-3">
            <p className="text-xs font-medium uppercase text-slate-500">
              {searchResults.length} matching policy excerpt(s)
            </p>
            {searchResults.map(({ policy, score, snippet }) => (
              <div
                key={policy.id}
                className="rounded-2xl border border-brand-200 bg-white p-5 shadow-sm dark:border-brand-900 dark:bg-slate-900"
              >
                <div className="flex items-center justify-between">
                  <h3 className="font-semibold text-slate-900 dark:text-white">{policy.title}</h3>
                  <span className="rounded-full bg-brand-50 px-2.5 py-0.5 text-xs font-medium text-brand-700 dark:bg-brand-900/40 dark:text-brand-100">
                    Relevance {score.toFixed(2)}
                  </span>
                </div>
                <p className="mt-2 text-sm text-slate-700 dark:text-slate-300">{snippet}</p>
              </div>
            ))}
          </div>
        ) : (
          <div className="grid gap-4 md:grid-cols-2">
            {policies.map((p) => (
              <article
                key={p.id}
                className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900"
              >
                <div className="flex items-center justify-between">
                  <span className="inline-flex items-center gap-1.5 rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-medium text-slate-700 dark:bg-slate-800 dark:text-slate-300">
                    <BookOpen className="h-3 w-3" />
                    {p.category}
                  </span>
                  <span className="text-xs text-slate-400">v{p.version}</span>
                </div>
                <h3 className="mt-3 text-base font-semibold text-slate-900 dark:text-white">
                  {p.title}
                </h3>
                <p className="mt-1 text-xs font-medium text-slate-500">{p.summary}</p>
                <p className="mt-3 text-sm leading-relaxed text-slate-700 dark:text-slate-300">
                  {p.content}
                </p>
              </article>
            ))}
          </div>
        )}
      </div>
    </PageWrapper>
  );
};
