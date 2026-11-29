"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { Bookmark, Clock, Trash2, User } from "lucide-react";
import { apiFetch, formatDate } from "@/lib/api";
import { useAuthStore } from "@/store/useAuthStore";
import type { ArticleSummary, PaginatedResponse } from "@/types/tenups";

interface SavedEntry {
  id: string;
  article: ArticleSummary;
  created_at: string;
}

interface HistoryEntry {
  id: number;
  article: ArticleSummary;
  read_count: number;
  last_read_at: string;
}

export default function ReaderProfilePage() {
  const { user, accessToken } = useAuthStore();
  const [saved, setSaved] = useState<SavedEntry[]>([]);
  const [history, setHistory] = useState<HistoryEntry[]>([]);
  const [tab, setTab] = useState<"saved" | "history">("saved");

  useEffect(() => {
    if (!accessToken) return;
    apiFetch<SavedEntry[]>("/reader/saved/", { token: accessToken })
      .then(setSaved)
      .catch(() => {});
    apiFetch<PaginatedResponse<HistoryEntry>>("/reader/history/", { token: accessToken })
      .then((res) => setHistory(res.results || []))
      .catch(() => {});
  }, [accessToken]);

  const removeSaved = async (id: string) => {
    if (!accessToken) return;
    await apiFetch(`/reader/saved/${id}/`, { method: "DELETE", token: accessToken });
    setSaved((prev) => prev.filter((s) => s.id !== id));
  };

  if (!user) {
    return (
      <div className="mx-auto max-w-xl px-4 py-20 text-center">
        <h1 className="font-display text-2xl font-black">Sign in to view your Reader Profile</h1>
        <Link
          href="/login"
          className="mt-4 inline-block rounded-xl bg-[#F97316] px-6 py-3 text-sm font-bold text-white"
        >
          Sign In →
        </Link>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-5xl space-y-8 px-4 py-10">
      <div className="flex flex-wrap items-center justify-between gap-4 rounded-3xl bg-[#0F172A] p-8 text-white">
        <div className="flex items-center gap-4">
          <div className="flex h-16 w-16 items-center justify-center rounded-2xl bg-[#F97316] text-2xl font-black">
            <User className="h-8 w-8" />
          </div>
          <div>
            <h1 className="font-display text-2xl font-black">{user.full_name}</h1>
            <p className="text-sm text-slate-300">{user.email}</p>
            <span className="mt-1 inline-block rounded-full bg-white/15 px-3 py-0.5 text-[11px] font-bold uppercase">
              {user.role?.name || user.role_slug}
            </span>
          </div>
        </div>
        <div className="flex gap-3 text-center">
          <div className="rounded-2xl bg-white/10 px-5 py-3">
            <p className="font-display text-2xl font-black">{saved.length}</p>
            <p className="text-[11px] text-slate-300">Saved</p>
          </div>
          <div className="rounded-2xl bg-white/10 px-5 py-3">
            <p className="font-display text-2xl font-black">{history.length}</p>
            <p className="text-[11px] text-slate-300">Read</p>
          </div>
        </div>
      </div>

      <div className="flex gap-2">
        <button
          type="button"
          onClick={() => setTab("saved")}
          className={`inline-flex items-center gap-2 rounded-xl px-4 py-2 text-xs font-bold ${
            tab === "saved" ? "bg-[#F97316] text-white" : "bg-white text-slate-700 dark:bg-slate-800 dark:text-slate-200"
          }`}
        >
          <Bookmark className="h-4 w-4" /> Saved Articles ({saved.length})
        </button>
        <button
          type="button"
          onClick={() => setTab("history")}
          className={`inline-flex items-center gap-2 rounded-xl px-4 py-2 text-xs font-bold ${
            tab === "history" ? "bg-[#F97316] text-white" : "bg-white text-slate-700 dark:bg-slate-800 dark:text-slate-200"
          }`}
        >
          <Clock className="h-4 w-4" /> Reading History ({history.length})
        </button>
      </div>

      {tab === "saved" ? (
        <div className="space-y-3">
          {saved.map((item) => (
            <div
              key={item.id}
              className="flex items-center justify-between gap-4 rounded-2xl border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900"
            >
              <div>
                <Link
                  href={`/article/${item.article.slug}`}
                  className="font-display text-base font-bold text-[#0F172A] hover:text-[#F97316] dark:text-white"
                >
                  {item.article.title}
                </Link>
                <p className="text-xs text-slate-500">
                  Saved {formatDate(item.created_at)} • {item.article.category?.name}
                </p>
              </div>
              <button
                type="button"
                onClick={() => removeSaved(item.id)}
                className="rounded-lg p-2 text-slate-400 hover:bg-red-50 hover:text-red-600"
                aria-label="Remove saved article"
              >
                <Trash2 className="h-4 w-4" />
              </button>
            </div>
          ))}
          {saved.length === 0 && (
            <p className="rounded-2xl border border-dashed border-slate-300 p-8 text-center text-sm text-slate-500">
              No saved articles yet. Click &quot;Save&quot; on any ranking to read it anytime.
            </p>
          )}
        </div>
      ) : (
        <div className="space-y-3">
          {history.map((h) => (
            <Link
              key={h.id}
              href={`/article/${h.article.slug}`}
              className="block rounded-2xl border border-slate-200 bg-white p-4 hover:border-[#F97316] dark:border-slate-800 dark:bg-slate-900"
            >
              <p className="font-display text-base font-bold text-[#0F172A] dark:text-white">
                {h.article.title}
              </p>
              <p className="text-xs text-slate-500">
                Last read {formatDate(h.last_read_at)} • {h.read_count} visits
              </p>
            </Link>
          ))}
          {history.length === 0 && (
            <p className="rounded-2xl border border-dashed border-slate-300 p-8 text-center text-sm text-slate-500">
              Your reading history will appear here as you explore TENUPS.
            </p>
          )}
        </div>
      )}
    </div>
  );
}
