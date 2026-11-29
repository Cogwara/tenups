"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import {
  Activity,
  BarChart3,
  BookOpen,
  Bot,
  Calendar,
  CheckCircle2,
  CloudDownload,
  Copy,
  Cpu,
  DollarSign,
  Edit3,
  FileText,
  FolderOpen,
  Globe,
  Image as ImageIcon,
  LayoutDashboard,
  Lightbulb,
  Mail,
  MessageSquare,
  Plus,
  Send,
  Settings,
  ShieldCheck,
  Tag as TagIcon,
  Users,
} from "lucide-react";
import { apiFetch, formatDate, formatNumber } from "@/lib/api";
import { useAuthStore } from "@/store/useAuthStore";
import type { ArticleDetail, ArticleSummary, Category } from "@/types/tenups";
import { AdminArticleEditor } from "./AdminArticleEditor";
import { AIStudioPanel } from "./AIStudioPanel";
import { LiveDataPullerPanel } from "./LiveDataPullerPanel";

type NavKey =
  | "dashboard"
  | "live_pull"
  | "content"
  | "ai_studio"
  | "topics"
  | "research"
  | "categories"
  | "tags"
  | "authors"
  | "users"
  | "comments"
  | "media"
  | "calendar"
  | "newsletter"
  | "ads"
  | "analytics"
  | "seo"
  | "ai_config"
  | "api_config"
  | "settings"
  | "audit";

const NAV_ITEMS: { key: NavKey; label: string; icon: React.ElementType }[] = [
  { key: "dashboard", label: "Dashboard", icon: LayoutDashboard },
  { key: "live_pull", label: "Live Data Puller", icon: CloudDownload },
  { key: "content", label: "Content Management", icon: FileText },
  { key: "ai_studio", label: "AI Content Studio", icon: Bot },
  { key: "topics", label: "Topic Discovery", icon: Lightbulb },
  { key: "research", label: "Research Library", icon: BookOpen },
  { key: "categories", label: "Categories", icon: FolderOpen },
  { key: "tags", label: "Tags", icon: TagIcon },
  { key: "authors", label: "Authors", icon: Users },
  { key: "users", label: "Users & Roles", icon: ShieldCheck },
  { key: "comments", label: "Comments", icon: MessageSquare },
  { key: "media", label: "Media Library", icon: ImageIcon },
  { key: "calendar", label: "Publishing Calendar", icon: Calendar },
  { key: "newsletter", label: "Newsletter", icon: Mail },
  { key: "ads", label: "Advertisements", icon: DollarSign },
  { key: "analytics", label: "Analytics", icon: BarChart3 },
  { key: "seo", label: "SEO Management", icon: Globe },
  { key: "ai_config", label: "AI Configuration", icon: Cpu },
  { key: "api_config", label: "API Configuration", icon: Activity },
  { key: "settings", label: "Settings", icon: Settings },
  { key: "audit", label: "Audit Logs", icon: ShieldCheck },
];

export function AdminWorkspace() {
  const { user, accessToken, isEditorial } = useAuthStore();
  const [active, setActive] = useState<NavKey>("dashboard");
  const [dashboard, setDashboard] = useState<any>(null);
  const [articles, setArticles] = useState<ArticleSummary[]>([]);
  const [categories, setCategories] = useState<Category[]>([]);
  const [topics, setTopics] = useState<any[]>([]);
  const [research, setResearch] = useState<any[]>([]);
  const [usersList, setUsersList] = useState<any[]>([]);
  const [comments, setComments] = useState<any[]>([]);
  const [media, setMedia] = useState<any[]>([]);
  const [schedules, setSchedules] = useState<any[]>([]);
  const [subscribers, setSubscribers] = useState<any[]>([]);
  const [ads, setAds] = useState<any[]>([]);
  const [affiliates, setAffiliates] = useState<any[]>([]);
  const [sponsored, setSponsored] = useState<any[]>([]);
  const [analytics, setAnalytics] = useState<any>(null);
  const [aiProviders, setAiProviders] = useState<any[]>([]);
  const [aiUsage, setAiUsage] = useState<any>(null);
  const [auditLogs, setAuditLogs] = useState<any[]>([]);
  const [tags, setTags] = useState<any[]>([]);

  const [editingArticle, setEditingArticle] = useState<ArticleDetail | null>(null);
  const [showEditor, setShowEditor] = useState(false);
  const [notice, setNotice] = useState("");

  const flash = (msg: string) => {
    setNotice(msg);
    setTimeout(() => setNotice(""), 4000);
  };

  const loadCore = useCallback(async () => {
    if (!accessToken) return;
    try {
      const [dash, arts, cats] = await Promise.all([
        apiFetch<any>("/admin/dashboard/", { token: accessToken }),
        apiFetch<{ results: ArticleSummary[] }>("/admin/articles/", { token: accessToken }),
        apiFetch<Category[]>("/admin/categories/", { token: accessToken }),
      ]);
      setDashboard(dash);
      setArticles(arts.results || []);
      setCategories(cats || []);
    } catch (e) {
      console.error(e);
    }
  }, [accessToken]);

  useEffect(() => {
    loadCore();
  }, [loadCore]);

  useEffect(() => {
    if (!accessToken) return;
    if (active === "topics") {
      apiFetch<any>("/admin/topics/", { token: accessToken }).then((d) => setTopics(d.results || d || [])).catch(() => {});
    } else if (active === "research") {
      apiFetch<any>("/admin/research/", { token: accessToken }).then((d) => setResearch(d.results || d || [])).catch(() => {});
    } else if (active === "users" || active === "authors") {
      apiFetch<any>("/admin/users/", { token: accessToken }).then((d) => setUsersList(d.results || d || [])).catch(() => {});
    } else if (active === "comments") {
      apiFetch<any>("/admin/comments/", { token: accessToken }).then((d) => setComments(d.results || d || [])).catch(() => {});
    } else if (active === "media") {
      apiFetch<any[]>("/admin/media/", { token: accessToken }).then(setMedia).catch(() => {});
    } else if (active === "calendar") {
      apiFetch<any>("/admin/schedule/", { token: accessToken }).then((d) => setSchedules(d.results || d || [])).catch(() => {});
    } else if (active === "newsletter") {
      apiFetch<any>("/admin/newsletter/subscribers/", { token: accessToken }).then((d) => setSubscribers(d.results || d || [])).catch(() => {});
    } else if (active === "ads") {
      Promise.all([
        apiFetch<any>("/admin/ads/", { token: accessToken }),
        apiFetch<any>("/admin/affiliates/", { token: accessToken }),
        apiFetch<any>("/admin/sponsored/", { token: accessToken }),
      ])
        .then(([a, af, sp]) => {
          setAds(a.results || a || []);
          setAffiliates(af.results || af || []);
          setSponsored(sp.results || sp || []);
        })
        .catch(() => {});
    } else if (active === "analytics") {
      apiFetch<any>("/admin/analytics/", { token: accessToken }).then(setAnalytics).catch(() => {});
    } else if (active === "ai_config") {
      Promise.all([
        apiFetch<any[]>("/admin/ai/providers/", { token: accessToken }),
        apiFetch<any>("/admin/ai/usage/", { token: accessToken }),
      ])
        .then(([p, u]) => {
          setAiProviders(p || []);
          setAiUsage(u);
        })
        .catch(() => {});
    } else if (active === "audit") {
      apiFetch<any>("/admin/audit-logs/", { token: accessToken }).then((d) => setAuditLogs(d.results || d || [])).catch(() => {});
    } else if (active === "tags") {
      apiFetch<any[]>("/admin/tags/", { token: accessToken }).then(setTags).catch(() => {});
    }
  }, [active, accessToken]);

  if (!user || !accessToken || !isEditorial()) {
    return (
      <div className="mx-auto max-w-xl px-4 py-20 text-center">
        <div className="rounded-3xl border border-slate-200 bg-white p-10 shadow-sm dark:border-slate-800 dark:bg-slate-900">
          <h1 className="font-display text-2xl font-black text-[#0F172A] dark:text-white">
            TENUPS Editorial Admin Access Required
          </h1>
          <p className="mt-2 text-sm text-slate-500">
            Sign in with an Administrator, Editor, or Author account to manage content,
            AI Studio, and platform analytics.
          </p>
          <Link
            href="/login"
            className="mt-6 inline-block rounded-xl bg-[#F97316] px-6 py-3 text-sm font-bold text-white"
          >
            Sign In to Admin Dashboard →
          </Link>
        </div>
      </div>
    );
  }

  const openEditorFor = async (articleId?: string) => {
    if (!articleId) {
      setEditingArticle(null);
      setShowEditor(true);
      return;
    }
    const detail = await apiFetch<ArticleDetail>(`/admin/articles/${articleId}/`, {
      token: accessToken,
    });
    setEditingArticle(detail);
    setShowEditor(true);
  };

  const articleAction = async (id: string, action: "approve" | "publish" | "duplicate") => {
    try {
      await apiFetch(`/admin/articles/${id}/${action}/`, {
        method: "POST",
        token: accessToken,
      });
      flash(`Article ${action}d successfully.`);
      loadCore();
    } catch (e) {
      flash(e instanceof Error ? e.message : "Action failed.");
    }
  };

  const setDefaultProvider = async (providerId: number) => {
    try {
      await apiFetch(`/admin/ai/providers/${providerId}/`, {
        method: "PATCH",
        token: accessToken,
        body: JSON.stringify({ is_default: true, is_active: true }),
      });
      const updated = await apiFetch<any[]>("/admin/ai/providers/", { token: accessToken });
      setAiProviders(updated);
      flash("Default AI provider updated.");
    } catch (e) {
      flash(e instanceof Error ? e.message : "Update failed.");
    }
  };

  const apiBase = process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8010/api/v1";

  return (
    <div className="mx-auto flex max-w-[1440px] flex-col gap-6 px-4 py-6 lg:flex-row">
      {/* SaaS Left Sidebar (Swipeable Glass Pills on Mobile Web, Vertical Dock on Desktop) */}
      <aside className="glass-dark w-full shrink-0 rounded-[28px] p-4 text-slate-300 lg:w-64">
        <div className="mb-3 flex items-center justify-between border-b border-white/10 pb-3 lg:block">
          <div>
            <p className="text-[10px] font-bold uppercase tracking-[0.2em] text-[#F97316]">
              TENUPS SaaS Admin
            </p>
            <p className="mt-0.5 text-xs font-semibold text-white">{user.full_name}</p>
          </div>
          <p className="rounded-full bg-white/10 px-2.5 py-0.5 text-[10px] font-bold text-slate-200 lg:mt-1 lg:inline-block">
            {user.role?.name || user.role_slug}
          </p>
        </div>
        <nav className="no-scrollbar flex gap-1.5 overflow-x-auto pb-1 lg:grid lg:grid-cols-1 lg:gap-1 lg:overflow-visible lg:pb-0">
          {NAV_ITEMS.map(({ key, label, icon: Icon }) => (
            <button
              key={key}
              type="button"
              onClick={() => setActive(key)}
              className={`flex shrink-0 items-center gap-2 rounded-full px-3.5 py-2 text-left text-xs font-semibold transition lg:rounded-xl lg:px-3 ${
                active === key
                  ? "bg-[#F97316] text-white shadow-[0_6px_18px_-4px_rgba(249,115,22,0.6)]"
                  : "bg-white/5 text-slate-300 hover:bg-white/10 hover:text-white lg:bg-transparent"
              }`}
            >
              <Icon className="h-3.5 w-3.5 shrink-0 lg:h-4 lg:w-4" />
              <span className="whitespace-nowrap lg:truncate">{label}</span>
            </button>
          ))}
        </nav>
      </aside>

      {/* Main Panel */}
      <div className="min-w-0 flex-1 space-y-6">
        {/* Header Bar */}
        <div className="flex flex-wrap items-center justify-between gap-4 rounded-3xl border border-slate-200 bg-white px-6 py-4 shadow-sm dark:border-slate-800 dark:bg-slate-900">
          <div>
            <h1 className="font-display text-2xl font-black text-[#0F172A] dark:text-white">
              {NAV_ITEMS.find((n) => n.key === active)?.label}
            </h1>
            <p className="text-xs text-slate-500">
              TENUPS Global Publishing Operations • API v1
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={() => setActive("live_pull")}
              className="inline-flex items-center gap-1.5 rounded-xl bg-[#0F172A] px-4 py-2 text-xs font-bold text-white shadow hover:bg-slate-800"
            >
              <CloudDownload className="h-4 w-4 text-[#F97316]" /> Pull Live Data
            </button>
            <button
              type="button"
              onClick={() => setActive("ai_studio")}
              className="inline-flex items-center gap-1.5 rounded-xl bg-slate-100 px-4 py-2 text-xs font-bold text-slate-800 hover:bg-slate-200 dark:bg-slate-800 dark:text-white"
            >
              <Bot className="h-4 w-4 text-[#F97316]" /> AI Studio
            </button>
            <button
              type="button"
              onClick={() => openEditorFor()}
              className="inline-flex items-center gap-1.5 rounded-xl bg-[#F97316] px-4 py-2 text-xs font-bold text-white shadow hover:bg-[#EA580C]"
            >
              <Plus className="h-4 w-4" /> New Article
            </button>
          </div>
        </div>

        {notice && (
          <div className="rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-xs font-bold text-emerald-800 dark:border-emerald-900 dark:bg-emerald-950/40 dark:text-emerald-300">
            {notice}
          </div>
        )}

        {/* 1. DASHBOARD */}
        {active === "dashboard" && dashboard && (
          <div className="space-y-6">
            <div className="flex flex-wrap items-center justify-between gap-4 rounded-2xl bg-gradient-to-r from-[#0F172A] to-slate-800 px-6 py-5 text-white shadow">
              <div>
                <p className="text-[11px] font-bold uppercase tracking-widest text-[#F97316]">
                  Live Internet Ingestion
                </p>
                <h2 className="mt-0.5 font-display text-lg font-black">
                  Pull Live Data from Reliable Sources to Populate Your Front Page
                </h2>
                <p className="text-xs text-slate-300">
                  World Bank API, GitHub API, Spaceflight News, Premium Times Nigeria, TechCabal, BBC RSS, and Wikipedia.
                </p>
              </div>
              <button
                type="button"
                onClick={() => setActive("live_pull")}
                className="inline-flex shrink-0 items-center gap-2 rounded-xl bg-[#F97316] px-5 py-2.5 text-xs font-black text-white shadow hover:bg-[#EA580C]"
              >
                <CloudDownload className="h-4 w-4" /> Open Live Data Puller →
              </button>
            </div>

            <div className="grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-4">
              {[
                { label: "Total Articles", value: dashboard.counts.total_articles },
                { label: "Published", value: dashboard.counts.published_articles },
                { label: "Drafts & Review", value: dashboard.counts.draft_articles },
                { label: "Scheduled", value: dashboard.counts.scheduled_articles },
                { label: "Total Visitors", value: formatNumber(dashboard.counts.total_visitors) },
                { label: "Page Views", value: formatNumber(dashboard.counts.page_views) },
                { label: "Newsletter Subs", value: dashboard.counts.newsletter_subscribers },
                { label: "AI Tokens Used", value: formatNumber(dashboard.ai_usage.total_tokens) },
              ].map((stat) => (
                <div
                  key={stat.label}
                  className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900"
                >
                  <p className="text-[11px] font-bold uppercase tracking-wider text-slate-500">
                    {stat.label}
                  </p>
                  <p className="mt-2 font-display text-3xl font-black text-[#0F172A] dark:text-white">
                    {stat.value}
                  </p>
                </div>
              ))}
            </div>

            <div className="grid gap-6 lg:grid-cols-2">
              <div className="rounded-2xl border border-slate-200 bg-white p-6 dark:border-slate-800 dark:bg-slate-900">
                <h2 className="mb-4 font-display text-base font-black">Most Popular Articles</h2>
                <div className="space-y-3">
                  {dashboard.most_popular_articles.map((a: any) => (
                    <div key={a.id} className="flex items-center justify-between gap-3 text-sm">
                      <Link href={`/article/${a.slug}`} className="truncate font-semibold hover:text-[#F97316]">
                        {a.title}
                      </Link>
                      <span className="shrink-0 rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-bold dark:bg-slate-800">
                        {formatNumber(a.views)} views
                      </span>
                    </div>
                  ))}
                </div>
              </div>

              <div className="rounded-2xl border border-slate-200 bg-white p-6 dark:border-slate-800 dark:bg-slate-900">
                <h2 className="mb-4 font-display text-base font-black">Trending Categories &amp; Recent Activity</h2>
                <div className="mb-4 flex flex-wrap gap-2">
                  {dashboard.trending_categories.map((c: any) => (
                    <span
                      key={c.slug}
                      className="rounded-lg bg-slate-100 px-3 py-1 text-xs font-bold dark:bg-slate-800"
                    >
                      {c.name}: {formatNumber(c.total_views || 0)} views
                    </span>
                  ))}
                </div>
                <div className="space-y-2 border-t border-slate-100 pt-3 text-xs dark:border-slate-800">
                  {dashboard.recent_activities.slice(0, 5).map((act: any) => (
                    <div key={act.id} className="flex items-center justify-between gap-2 text-slate-600 dark:text-slate-400">
                      <span className="truncate">{act.summary}</span>
                      <span className="shrink-0 text-[11px] text-slate-400">{formatDate(act.created_at)}</span>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </div>
        )}

        {/* 1B. LIVE INTERNET DATA PULLER */}
        {active === "live_pull" && (
          <LiveDataPullerPanel
            token={accessToken}
            categories={categories}
            onPulled={(arts) => {
              flash(`Pulled ${arts.length} live Top 10 article(s) from reliable internet sources!`);
              loadCore();
            }}
          />
        )}

        {/* 2. CONTENT MANAGEMENT */}
        {active === "content" && (
          <div className="overflow-x-auto rounded-2xl border border-slate-200 bg-white shadow-sm dark:border-slate-800 dark:bg-slate-900">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-slate-200 bg-slate-50 uppercase text-slate-500 dark:border-slate-800 dark:bg-slate-950">
                <tr>
                  <th className="px-4 py-3">Title</th>
                  <th className="px-4 py-3">Category</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3">Views</th>
                  <th className="px-4 py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {articles.map((art) => (
                  <tr key={art.id} className="hover:bg-slate-50/70 dark:hover:bg-slate-800/40">
                    <td className="px-4 py-3 font-semibold text-slate-900 dark:text-white">
                      <div className="max-w-md truncate">{art.title}</div>
                      <span className="text-[10px] text-slate-400">
                        {art.article_type_display} {art.ai_generated ? "• AI Assisted" : ""}
                      </span>
                    </td>
                    <td className="px-4 py-3">{art.category?.name}</td>
                    <td className="px-4 py-3">
                      <span
                        className={`rounded-full px-2.5 py-0.5 text-[10px] font-bold uppercase ${
                          art.status === "published"
                            ? "bg-emerald-100 text-emerald-800"
                            : art.status === "ai_generated"
                            ? "bg-purple-100 text-purple-800"
                            : "bg-amber-100 text-amber-800"
                        }`}
                      >
                        {art.status_display}
                      </span>
                    </td>
                    <td className="px-4 py-3">{formatNumber(art.views)}</td>
                    <td className="px-4 py-3 text-right">
                      <div className="inline-flex items-center gap-1.5">
                        <button
                          type="button"
                          onClick={() => openEditorFor(art.id)}
                          className="rounded-lg bg-slate-100 p-1.5 hover:bg-slate-200 dark:bg-slate-800"
                          title="Edit"
                        >
                          <Edit3 className="h-3.5 w-3.5" />
                        </button>
                        {art.status !== "published" && (
                          <>
                            <button
                              type="button"
                              onClick={() => articleAction(art.id, "approve")}
                              className="rounded-lg bg-blue-50 p-1.5 text-blue-700 hover:bg-blue-100"
                              title="Approve"
                            >
                              <CheckCircle2 className="h-3.5 w-3.5" />
                            </button>
                            <button
                              type="button"
                              onClick={() => articleAction(art.id, "publish")}
                              className="rounded-lg bg-emerald-50 p-1.5 text-emerald-700 hover:bg-emerald-100"
                              title="Publish"
                            >
                              <Send className="h-3.5 w-3.5" />
                            </button>
                          </>
                        )}
                        <button
                          type="button"
                          onClick={() => articleAction(art.id, "duplicate")}
                          className="rounded-lg bg-slate-100 p-1.5 hover:bg-slate-200 dark:bg-slate-800"
                          title="Duplicate"
                        >
                          <Copy className="h-3.5 w-3.5" />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {/* 3. AI CONTENT STUDIO */}
        {active === "ai_studio" && (
          <AIStudioPanel
            token={accessToken}
            categories={categories}
            onArticleCreated={(art) => {
              flash(`AI draft "${art.title}" saved as AI Generated (awaiting human review).`);
              loadCore();
            }}
          />
        )}

        {/* 4. TOPIC DISCOVERY */}
        {active === "topics" && (
          <div className="space-y-3">
            {topics.map((t) => (
              <div key={t.id} className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900">
                <div>
                  <h3 className="font-display text-sm font-bold">{t.topic}</h3>
                  <p className="text-xs text-slate-500">
                    {t.category_name || "General"} • {t.region_focus} • Score: {t.trend_score} • {t.is_reader_suggestion ? "Reader Pitch" : "Editorial"}
                  </p>
                </div>
                <span className="rounded-full bg-orange-100 px-3 py-1 text-[11px] font-bold uppercase text-[#F97316]">
                  {t.status}
                </span>
              </div>
            ))}
          </div>
        )}

        {/* 5. RESEARCH LIBRARY */}
        {active === "research" && (
          <div className="space-y-3">
            {research.map((r) => (
              <div key={r.id} className="rounded-2xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
                <div className="flex items-center justify-between gap-2">
                  <h3 className="font-display text-base font-bold">{r.title}</h3>
                  <span className={`rounded-full px-3 py-0.5 text-xs font-bold ${r.human_approved ? "bg-emerald-100 text-emerald-800" : "bg-amber-100 text-amber-800"}`}>
                    {r.human_approved ? "Human Approved" : "Awaiting Approval"}
                  </span>
                </div>
                <p className="mt-2 text-xs text-slate-600 dark:text-slate-400">{r.summary}</p>
              </div>
            ))}
          </div>
        )}

        {/* 6. CATEGORIES */}
        {active === "categories" && (
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {categories.map((c) => (
              <div key={c.slug} className="rounded-2xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
                <span className="inline-block h-2 w-8 rounded-full" style={{ backgroundColor: c.color }} />
                <h3 className="mt-2 font-display text-lg font-bold">{c.name}</h3>
                <p className="mt-1 text-xs text-slate-500">{c.description}</p>
                <p className="mt-3 text-xs font-bold text-[#F97316]">{c.articles_count} articles</p>
              </div>
            ))}
          </div>
        )}

        {/* 7. TAGS */}
        {active === "tags" && (
          <div className="flex flex-wrap gap-2 rounded-2xl border border-slate-200 bg-white p-6 dark:border-slate-800 dark:bg-slate-900">
            {tags.map((t) => (
              <span key={t.id} className="rounded-full bg-slate-100 px-3.5 py-1.5 text-xs font-bold dark:bg-slate-800">
                #{t.name} ({t.articles_count})
              </span>
            ))}
          </div>
        )}

        {/* 8 & 9. AUTHORS & USERS */}
        {(active === "users" || active === "authors") && (
          <div className="overflow-x-auto rounded-2xl border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-slate-200 bg-slate-50 uppercase text-slate-500 dark:border-slate-800 dark:bg-slate-950">
                <tr>
                  <th className="px-4 py-3">Name</th>
                  <th className="px-4 py-3">Email</th>
                  <th className="px-4 py-3">Role</th>
                  <th className="px-4 py-3">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {usersList.map((u) => (
                  <tr key={u.id}>
                    <td className="px-4 py-3 font-bold">{u.full_name}</td>
                    <td className="px-4 py-3">{u.email}</td>
                    <td className="px-4 py-3">
                      <span className="rounded-full bg-slate-100 px-2.5 py-0.5 font-bold uppercase dark:bg-slate-800">
                        {u.role?.name || u.role_slug}
                      </span>
                    </td>
                    <td className="px-4 py-3">{u.is_active ? "Active" : "Inactive"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {/* 10. COMMENTS */}
        {active === "comments" && (
          <div className="space-y-3">
            {comments.map((c) => (
              <div key={c.id} className="rounded-2xl border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900">
                <div className="flex items-center justify-between text-xs">
                  <span className="font-bold">{c.author_name} on <em>{c.article_title}</em></span>
                  <span className="rounded-full bg-slate-100 px-2.5 py-0.5 uppercase dark:bg-slate-800">
                    {c.is_correction_feedback ? "Correction" : c.status}
                  </span>
                </div>
                <p className="mt-2 text-sm text-slate-700 dark:text-slate-300">{c.body}</p>
              </div>
            ))}
          </div>
        )}

        {/* 11. MEDIA LIBRARY */}
        {active === "media" && (
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {media.map((m) => (
              <div key={m.id} className="overflow-hidden rounded-2xl border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
                <img src={m.thumbnail_url || m.url} alt={m.alt_text} className="aspect-[16/10] w-full object-cover" />
                <div className="p-3 text-xs">
                  <p className="truncate font-bold">{m.title}</p>
                  <p className="text-[11px] text-slate-500">{m.license_type} • {m.credit || m.attribution}</p>
                </div>
              </div>
            ))}
          </div>
        )}

        {/* 12. PUBLISHING CALENDAR */}
        {active === "calendar" && (
          <div className="space-y-3">
            {schedules.map((s) => (
              <div key={s.id} className="flex items-center justify-between rounded-2xl border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900">
                <div>
                  <p className="font-display text-sm font-bold">{s.article_title}</p>
                  <p className="text-xs text-slate-500">Scheduled for: {formatDate(s.scheduled_for)} • {s.notes}</p>
                </div>
                <span className="rounded-full bg-blue-100 px-3 py-1 text-xs font-bold uppercase text-blue-800">{s.status}</span>
              </div>
            ))}
          </div>
        )}

        {/* 13. NEWSLETTER */}
        {active === "newsletter" && (
          <div className="rounded-2xl border border-slate-200 bg-white p-6 dark:border-slate-800 dark:bg-slate-900">
            <h2 className="mb-4 font-display text-base font-black">Subscribers ({subscribers.length})</h2>
            <div className="space-y-2 text-xs">
              {subscribers.map((sub) => (
                <div key={sub.id} className="flex items-center justify-between border-b border-slate-100 py-2 dark:border-slate-800">
                  <span><strong>{sub.email}</strong> {sub.name && `(${sub.name})`}</span>
                  <span className={sub.is_active ? "text-emerald-600 font-bold" : "text-slate-400"}>
                    {sub.is_active ? "Active" : "Unsubscribed"}
                  </span>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* 14. MONETISATION (ADS, AFFILIATES, SPONSORED) */}
        {active === "ads" && (
          <div className="grid gap-6 lg:grid-cols-3">
            <div className="rounded-2xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
              <h3 className="mb-3 font-display text-sm font-black uppercase">AdSense / Display ({ads.length})</h3>
              {ads.map((a) => (
                <div key={a.id} className="mb-2 rounded-xl bg-slate-50 p-3 text-xs dark:bg-slate-800">
                  <p className="font-bold">{a.name}</p>
                  <p className="text-slate-500">{a.placement} • {formatNumber(a.impressions)} imp • {a.clicks} clicks</p>
                </div>
              ))}
            </div>
            <div className="rounded-2xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
              <h3 className="mb-3 font-display text-sm font-black uppercase">Affiliate Links ({affiliates.length})</h3>
              {affiliates.map((af) => (
                <div key={af.id} className="mb-2 rounded-xl bg-slate-50 p-3 text-xs dark:bg-slate-800">
                  <p className="font-bold">{af.product_name}</p>
                  <p className="text-slate-500">{af.merchant} • {af.clicks} clicks</p>
                </div>
              ))}
            </div>
            <div className="rounded-2xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
              <h3 className="mb-3 font-display text-sm font-black uppercase">Sponsored Campaigns ({sponsored.length})</h3>
              {sponsored.map((sp) => (
                <div key={sp.id} className="mb-2 rounded-xl bg-slate-50 p-3 text-xs dark:bg-slate-800">
                  <p className="font-bold">{sp.campaign_name}</p>
                  <p className="text-slate-500">{sp.advertiser_name} • {sp.currency} {sp.budget_amount}</p>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* 15. ANALYTICS */}
        {active === "analytics" && analytics && (
          <div className="grid gap-6 lg:grid-cols-2">
            <div className="rounded-2xl border border-slate-200 bg-white p-6 dark:border-slate-800 dark:bg-slate-900">
              <h3 className="mb-4 font-display text-base font-black">Category Performance</h3>
              <div className="space-y-2 text-xs">
                {analytics.category_performance.map((c: any) => (
                  <div key={c.slug} className="flex justify-between border-b border-slate-100 py-2 dark:border-slate-800">
                    <span className="font-bold">{c.name}</span>
                    <span>{formatNumber(c.views || 0)} views • {c.published_count} articles</span>
                  </div>
                ))}
              </div>
            </div>
            <div className="rounded-2xl border border-slate-200 bg-white p-6 dark:border-slate-800 dark:bg-slate-900">
              <h3 className="mb-4 font-display text-base font-black">Top Search Queries</h3>
              <div className="space-y-2 text-xs">
                {analytics.top_search_queries.map((q: any) => (
                  <div key={q.query} className="flex justify-between border-b border-slate-100 py-2 dark:border-slate-800">
                    <span>{q.query}</span>
                    <span className="font-bold text-[#F97316]">{q.count} searches</span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}

        {/* 16. SEO MANAGEMENT */}
        {active === "seo" && (
          <div className="space-y-3">
            {articles.map((art) => (
              <div key={art.id} className="flex flex-wrap items-center justify-between gap-2 rounded-2xl border border-slate-200 bg-white p-4 text-xs dark:border-slate-800 dark:bg-slate-900">
                <div>
                  <p className="font-bold text-slate-900 dark:text-white">{art.title}</p>
                  <p className="text-slate-500">Slug: /article/{art.slug}</p>
                </div>
                <span className="rounded-full bg-emerald-100 px-3 py-1 font-bold text-emerald-800">
                  JSON-LD + OpenGraph Ready
                </span>
              </div>
            ))}
          </div>
        )}

        {/* 17. AI CONFIGURATION */}
        {active === "ai_config" && (
          <div className="space-y-6">
            <div className="grid gap-4 md:grid-cols-3">
              {aiProviders.map((p) => (
                <div key={p.id} className="rounded-2xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
                  <div className="flex items-center justify-between">
                    <h3 className="font-display text-base font-black">{p.name}</h3>
                    {p.is_default && (
                      <span className="rounded-full bg-[#F97316] px-2.5 py-0.5 text-[10px] font-bold uppercase text-white">
                        Default
                      </span>
                    )}
                  </div>
                  <p className="mt-1 text-xs text-slate-500">{p.role_description}</p>
                  <div className="mt-3 space-y-1 text-xs">
                    <p>Model: <code>{p.model_name}</code></p>
                    <p>Priority: #{p.priority}</p>
                    <p>
                      Key Status:{" "}
                      <strong className={p.api_key_configured ? "text-emerald-600" : "text-amber-600"}>
                        {p.api_key_configured ? "Configured via Env" : `Set ${p.api_key_env_var || "Host"} in .env`}
                      </strong>
                    </p>
                  </div>
                  {!p.is_default && (
                    <button
                      type="button"
                      onClick={() => setDefaultProvider(p.id)}
                      className="mt-4 w-full rounded-xl bg-[#0F172A] py-2 text-xs font-bold text-white hover:bg-[#F97316]"
                    >
                      Set as Default Provider
                    </button>
                  )}
                </div>
              ))}
            </div>
            {aiUsage && (
              <div className="rounded-2xl border border-slate-200 bg-white p-6 text-xs dark:border-slate-800 dark:bg-slate-900">
                <h3 className="mb-3 font-display text-base font-black">AI Usage Telemetry</h3>
                <p>Total Requests: <strong>{aiUsage.totals.total_requests}</strong> • Total Tokens: <strong>{formatNumber(aiUsage.totals.total_tokens)}</strong></p>
              </div>
            )}
          </div>
        )}

        {/* 18. API CONFIGURATION */}
        {active === "api_config" && (
          <div className="rounded-2xl border border-slate-200 bg-white p-6 text-sm space-y-3 dark:border-slate-800 dark:bg-slate-900">
            <h2 className="font-display text-lg font-black">API-First &amp; Mobile Readiness (v1)</h2>
            <p className="text-xs text-slate-600 dark:text-slate-400">
              The Django REST Framework backend is strictly decoupled from Next.js and ready for the Phase 6 React Native (Expo) Android &amp; iOS apps.
            </p>
            <div className="grid gap-3 sm:grid-cols-2 text-xs">
              <div className="rounded-xl bg-slate-50 p-4 dark:bg-slate-800">
                <p className="font-bold">Base REST API URL</p>
                <code>{apiBase}</code>
              </div>
              <div className="rounded-xl bg-slate-50 p-4 dark:bg-slate-800">
                <p className="font-bold">Swagger / OpenAPI Docs</p>
                <code>{apiBase.replace("/api/v1", "/api/docs/")}</code>
              </div>
            </div>
          </div>
        )}

        {/* 19. SETTINGS */}
        {active === "settings" && (
          <div className="rounded-2xl border border-slate-200 bg-white p-6 text-xs space-y-3 dark:border-slate-800 dark:bg-slate-900">
            <h2 className="font-display text-lg font-black">Platform Settings</h2>
            <p>Supported Currencies: <strong>USD, NGN, GBP, EUR</strong></p>
            <p>Primary Markets: <strong>Global, Africa, Nigeria</strong></p>
            <p>Auto-Publish AI Drafts: <strong className="text-emerald-600">Disabled (Strict Human Approval Required)</strong></p>
            <p>Free-Tier Mode: <strong className="text-emerald-600">Active (Gemini / Groq / Supabase / Vercel / Cloudinary)</strong></p>
          </div>
        )}

        {/* 20. AUDIT LOGS */}
        {active === "audit" && (
          <div className="space-y-2 rounded-2xl border border-slate-200 bg-white p-5 text-xs dark:border-slate-800 dark:bg-slate-900">
            {auditLogs.map((log) => (
              <div key={log.id} className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 py-2 dark:border-slate-800">
                <span>
                  <strong className="text-[#F97316]">[{log.action}]</strong> {log.summary}{" "}
                  <span className="text-slate-400">by {log.user_email}</span>
                </span>
                <span className="text-slate-400">{formatDate(log.created_at)}</span>
              </div>
            ))}
          </div>
        )}
      </div>

      {showEditor && (
        <AdminArticleEditor
          token={accessToken}
          categories={categories}
          article={editingArticle}
          onClose={() => setShowEditor(false)}
          onSaved={loadCore}
        />
      )}
    </div>
  );
}
