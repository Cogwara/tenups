"use client";

import React, { useState } from "react";
import {
  Bot,
  FileText,
  Lightbulb,
  Search,
  Share2,
  ShieldAlert,
  Sparkles,
} from "lucide-react";
import { apiFetch } from "@/lib/api";
import type { ArticleDetail, Category } from "@/types/tenups";

interface Props {
  token: string;
  categories: Category[];
  onArticleCreated: (article: ArticleDetail) => void;
}

export function AIStudioPanel({ token, categories, onArticleCreated }: Props) {
  const [subTab, setSubTab] = useState<"topics" | "research" | "article" | "social">("article");
  const [provider, setProvider] = useState("");
  const [categorySlug, setCategorySlug] = useState("nigeria");
  const [regionFocus, setRegionFocus] = useState("nigeria");
  const [topic, setTopic] = useState("Top 10 Fastest-Growing Digital Banks in Nigeria");
  const [criteria, setCriteria] = useState("Regulatory licensing, active users, uptime, and customer trust.");
  const [articleType, setArticleType] = useState("top_10");
  const [topicCount, setTopicCount] = useState(10);
  const [saveIdeas, setSaveIdeas] = useState(true);
  const [videoDuration, setVideoDuration] = useState("60 seconds");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<Record<string, unknown> | null>(null);
  const [error, setError] = useState("");

  const runAction = async () => {
    setLoading(true);
    setError("");
    setResult(null);
    try {
      if (subTab === "topics") {
        const res = await apiFetch<Record<string, unknown>>("/admin/ai/topics/", {
          method: "POST",
          token,
          body: JSON.stringify({
            category_slug: categorySlug,
            region_focus: regionFocus,
            count: topicCount,
            save_ideas: saveIdeas,
            provider,
          }),
        });
        setResult(res);
      } else if (subTab === "research") {
        const res = await apiFetch<Record<string, unknown>>("/admin/ai/research/", {
          method: "POST",
          token,
          body: JSON.stringify({
            topic,
            category_slug: categorySlug,
            ranking_criteria: criteria,
            provider,
          }),
        });
        setResult(res);
      } else if (subTab === "article") {
        const res = await apiFetch<{ article: ArticleDetail } & Record<string, unknown>>(
          "/admin/ai/generate-article/",
          {
            method: "POST",
            token,
            body: JSON.stringify({
              topic,
              category_slug: categorySlug,
              article_type: articleType,
              ranking_criteria: criteria,
              provider,
            }),
          }
        );
        setResult(res);
        if (res.article) onArticleCreated(res.article);
      } else if (subTab === "social") {
        const res = await apiFetch<Record<string, unknown>>("/admin/ai/social-content/", {
          method: "POST",
          token,
          body: JSON.stringify({
            title: topic,
            summary: criteria,
            video_duration: videoDuration,
            provider,
          }),
        });
        setResult(res);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "AI request failed.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Editorial Safety Banner */}
      <div className="flex items-start gap-3 rounded-2xl border border-amber-200 bg-amber-50 p-4 text-xs text-amber-900 dark:border-amber-900/50 dark:bg-amber-950/30 dark:text-amber-200">
        <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-amber-600" />
        <div>
          <strong>Human-in-the-Loop Editorial Guardrail:</strong> All AI-generated
          articles are strictly saved as <code>AI Generated</code> drafts and NEVER
          auto-published. Editors must verify citations, facts, and rankings before
          approval.
        </div>
      </div>

      {/* Mode Tabs */}
      <div className="flex flex-wrap gap-2">
        {[
          { key: "topics", label: "Topic Discovery (up to 30)", icon: Lightbulb },
          { key: "research", label: "Research Assistant", icon: Search },
          { key: "article", label: "Article Generator", icon: FileText },
          { key: "social", label: "Social & Video Scripts", icon: Share2 },
        ].map(({ key, label, icon: Icon }) => (
          <button
            key={key}
            type="button"
            onClick={() => {
              setSubTab(key as typeof subTab);
              setResult(null);
            }}
            className={`inline-flex items-center gap-1.5 rounded-xl px-4 py-2.5 text-xs font-bold transition ${
              subTab === key
                ? "bg-[#0F172A] text-white dark:bg-[#F97316]"
                : "bg-white text-slate-700 border border-slate-200 hover:bg-slate-50 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-300"
            }`}
          >
            <Icon className="h-3.5 w-3.5" /> {label}
          </button>
        ))}
      </div>

      {/* Controls Card */}
      <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900">
        <div className="grid gap-4 sm:grid-cols-3">
          <div>
            <label className="mb-1 block text-xs font-bold uppercase text-slate-500">
              AI Provider (Auto-Fallback Enabled)
            </label>
            <select
              value={provider}
              onChange={(e) => setProvider(e.target.value)}
              className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2.5 text-sm dark:border-slate-700 dark:bg-slate-800"
            >
              <option value="">Default Priority (Gemini → Groq → Ollama)</option>
              <option value="gemini">Google Gemini</option>
              <option value="groq">Groq</option>
              <option value="ollama">Ollama (Local)</option>
            </select>
          </div>
          <div>
            <label className="mb-1 block text-xs font-bold uppercase text-slate-500">Category</label>
            <select
              value={categorySlug}
              onChange={(e) => setCategorySlug(e.target.value)}
              className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2.5 text-sm dark:border-slate-700 dark:bg-slate-800"
            >
              {categories.map((c) => (
                <option key={c.slug} value={c.slug}>{c.name}</option>
              ))}
            </select>
          </div>

          {subTab === "topics" ? (
            <div className="grid grid-cols-2 gap-2">
              <div>
                <label className="mb-1 block text-xs font-bold uppercase text-slate-500">Region</label>
                <select
                  value={regionFocus}
                  onChange={(e) => setRegionFocus(e.target.value)}
                  className="w-full rounded-xl border border-slate-200 bg-slate-50 px-2 py-2.5 text-sm dark:border-slate-700 dark:bg-slate-800"
                >
                  <option value="global">Global</option>
                  <option value="africa">Africa</option>
                  <option value="nigeria">Nigeria</option>
                </select>
              </div>
              <div>
                <label className="mb-1 block text-xs font-bold uppercase text-slate-500">Count (1-30)</label>
                <input
                  type="number"
                  min={1}
                  max={30}
                  value={topicCount}
                  onChange={(e) => setTopicCount(Number(e.target.value))}
                  className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2.5 text-sm dark:border-slate-700 dark:bg-slate-800"
                />
              </div>
            </div>
          ) : subTab === "social" ? (
            <div>
              <label className="mb-1 block text-xs font-bold uppercase text-slate-500">Video Duration</label>
              <select
                value={videoDuration}
                onChange={(e) => setVideoDuration(e.target.value)}
                className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2.5 text-sm dark:border-slate-700 dark:bg-slate-800"
              >
                <option value="30 seconds">30 seconds</option>
                <option value="60 seconds">60 seconds</option>
                <option value="90 seconds">90 seconds</option>
              </select>
            </div>
          ) : (
            <div>
              <label className="mb-1 block text-xs font-bold uppercase text-slate-500">Article Format</label>
              <select
                value={articleType}
                onChange={(e) => setArticleType(e.target.value)}
                className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2.5 text-sm dark:border-slate-700 dark:bg-slate-800"
              >
                <option value="top_10">Top 10</option>
                <option value="top_20">Top 20</option>
                <option value="ranked_list">Ranked List</option>
                <option value="comparison">Comparison</option>
                <option value="explainer">Explainer</option>
              </select>
            </div>
          )}

          {subTab !== "topics" && (
            <>
              <div className="sm:col-span-3">
                <label className="mb-1 block text-xs font-bold uppercase text-slate-500">
                  Topic / Headline
                </label>
                <input
                  type="text"
                  value={topic}
                  onChange={(e) => setTopic(e.target.value)}
                  className="w-full rounded-xl border border-slate-200 bg-slate-50 px-4 py-2.5 text-sm dark:border-slate-700 dark:bg-slate-800"
                />
              </div>
              <div className="sm:col-span-3">
                <label className="mb-1 block text-xs font-bold uppercase text-slate-500">
                  Ranking Criteria / Editorial Brief Notes
                </label>
                <textarea
                  rows={2}
                  value={criteria}
                  onChange={(e) => setCriteria(e.target.value)}
                  className="w-full rounded-xl border border-slate-200 bg-slate-50 px-4 py-2.5 text-sm dark:border-slate-700 dark:bg-slate-800"
                />
              </div>
            </>
          )}
        </div>

        {subTab === "topics" && (
          <label className="mt-4 inline-flex items-center gap-2 text-xs font-semibold text-slate-600 dark:text-slate-400">
            <input
              type="checkbox"
              checked={saveIdeas}
              onChange={(e) => setSaveIdeas(e.target.checked)}
            />
            Save discovered topics directly to Topic Discovery queue
          </label>
        )}

        <div className="mt-5 flex items-center justify-between">
          {error ? (
            <p className="text-xs font-bold text-red-600">{error}</p>
          ) : (
            <span className="inline-flex items-center gap-1 text-xs text-slate-500">
              <Bot className="h-4 w-4 text-[#F97316]" /> Tenups AI Editorial Assistant
            </span>
          )}
          <button
            type="button"
            disabled={loading}
            onClick={runAction}
            className="inline-flex items-center gap-2 rounded-xl bg-[#F97316] px-6 py-2.5 text-xs font-bold text-white shadow hover:bg-[#EA580C] disabled:opacity-60"
          >
            <Sparkles className="h-4 w-4" />
            {loading ? "Generating..." : "Run AI Assistant"}
          </button>
        </div>
      </div>

      {/* Output Viewer */}
      {result && (
        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900">
          <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
            <h3 className="font-display text-base font-black text-[#0F172A] dark:text-white">
              AI Output
            </h3>
            <div className="flex items-center gap-2 text-xs">
              <span className="rounded-full bg-slate-100 px-3 py-1 font-bold dark:bg-slate-800">
                Provider: {String(result.provider_used || "n/a")}
              </span>
              {Boolean(result.used_template_fallback) && (
                <span className="rounded-full bg-amber-100 px-3 py-1 font-bold text-amber-800">
                  Offline Scaffold (Set GEMINI_API_KEY / GROQ_API_KEY for live LLM)
                </span>
              )}
            </div>
          </div>
          <pre className="max-h-96 overflow-auto rounded-xl bg-slate-950 p-4 text-xs text-emerald-300">
            {JSON.stringify(result, null, 2)}
          </pre>
        </div>
      )}
    </div>
  );
}
