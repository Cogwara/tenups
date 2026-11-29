"use client";

import React, { useState } from "react";
import {
  CheckCircle2,
  Eye,
  Monitor,
  Plus,
  Save,
  Smartphone,
  Trash2,
  X,
} from "lucide-react";
import { apiFetch } from "@/lib/api";
import type { ArticleDetail, Category } from "@/types/tenups";

interface EditableRankItem {
  number: number;
  title: string;
  subtitle: string;
  description: string;
  image: string;
  source_name: string;
  source: string;
  key_facts: string[];
}

interface Props {
  token: string;
  categories: Category[];
  article?: ArticleDetail | null;
  onClose: () => void;
  onSaved: () => void;
}

export function AdminArticleEditor({
  token,
  categories,
  article,
  onClose,
  onSaved,
}: Props) {
  const [title, setTitle] = useState(article?.title || "");
  const [subtitle, setSubtitle] = useState(article?.subtitle || "");
  const [categorySlug, setCategorySlug] = useState(
    article?.category?.slug || categories[0]?.slug || "world"
  );
  const [articleType, setArticleType] = useState(article?.article_type || "top_10");
  const [introduction, setIntroduction] = useState(article?.introduction || "");
  const [conclusion, setConclusion] = useState(article?.conclusion || "");
  const [rankingCriteria, setRankingCriteria] = useState(article?.ranking_criteria || "");
  const [featuredImage, setFeaturedImage] = useState(article?.featured_image || "");
  const [seoTitle, setSeoTitle] = useState(article?.seo_title || "");
  const [metaDescription, setMetaDescription] = useState(article?.meta_description || "");
  const [tagsCsv, setTagsCsv] = useState(
    article?.tags?.map((t) => t.name).join(", ") || ""
  );
  const [statusVal, setStatusVal] = useState(article?.status || "draft");
  const [items, setItems] = useState<EditableRankItem[]>(
    article?.ranking_items?.length
      ? article.ranking_items.map((r) => ({
          number: r.number,
          title: r.title,
          subtitle: r.subtitle || "",
          description: r.description,
          image: r.image || "",
          source_name: r.source_name || "",
          source: r.source || "",
          key_facts: r.key_facts || [],
        }))
      : [
          {
            number: 1,
            title: "",
            subtitle: "",
            description: "",
            image: "",
            source_name: "",
            source: "",
            key_facts: [],
          },
        ]
  );

  const [previewMode, setPreviewMode] = useState<"edit" | "desktop" | "mobile">("edit");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  const addItem = () => {
    const nextNum = items.length ? Math.max(...items.map((i) => i.number)) + 1 : 1;
    setItems([
      {
        number: nextNum,
        title: "",
        subtitle: "",
        description: "",
        image: "",
        source_name: "",
        source: "",
        key_facts: [],
      },
      ...items,
    ]);
  };

  const updateItem = (idx: number, patch: Partial<EditableRankItem>) => {
    setItems((prev) => prev.map((it, i) => (i === idx ? { ...it, ...patch } : it)));
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setError("");
    try {
      const payload = {
        title,
        subtitle,
        category_slug: categorySlug,
        article_type: articleType,
        introduction,
        conclusion,
        ranking_criteria: rankingCriteria,
        featured_image: featuredImage,
        seo_title: seoTitle,
        meta_description: metaDescription,
        status: statusVal,
        tag_names: tagsCsv
          .split(",")
          .map((t) => t.trim())
          .filter(Boolean),
        ranking_items: items
          .filter((it) => it.title.trim())
          .map((it) => ({
            ...it,
            number: Number(it.number),
          })),
      };

      if (article?.id) {
        await apiFetch(`/admin/articles/${article.id}/`, {
          method: "PUT",
          token,
          body: JSON.stringify(payload),
        });
      } else {
        await apiFetch("/admin/articles/", {
          method: "POST",
          token,
          body: JSON.stringify(payload),
        });
      }
      onSaved();
      onClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save article.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 p-4 backdrop-blur-sm">
      <div className="flex max-h-[92vh] w-full max-w-5xl flex-col overflow-hidden rounded-3xl border border-slate-200 bg-white shadow-2xl dark:border-slate-800 dark:bg-slate-900">
        {/* Top bar */}
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 px-6 py-4 dark:border-slate-800">
          <div>
            <h2 className="font-display text-lg font-black text-[#0F172A] dark:text-white">
              {article ? "Edit Article & Rankings" : "Create New TENUPS Article"}
            </h2>
            <p className="text-xs text-slate-500">
              Manage ranking items, citations, SEO metadata, and live desktop/mobile preview.
            </p>
          </div>
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => setPreviewMode("edit")}
              className={`rounded-lg px-3 py-1.5 text-xs font-bold ${
                previewMode === "edit" ? "bg-[#0F172A] text-white" : "bg-slate-100 text-slate-600 dark:bg-slate-800 dark:text-slate-300"
              }`}
            >
              Editor
            </button>
            <button
              type="button"
              onClick={() => setPreviewMode("desktop")}
              className={`inline-flex items-center gap-1 rounded-lg px-3 py-1.5 text-xs font-bold ${
                previewMode === "desktop" ? "bg-[#F97316] text-white" : "bg-slate-100 text-slate-600 dark:bg-slate-800 dark:text-slate-300"
              }`}
            >
              <Monitor className="h-3.5 w-3.5" /> Desktop Preview
            </button>
            <button
              type="button"
              onClick={() => setPreviewMode("mobile")}
              className={`inline-flex items-center gap-1 rounded-lg px-3 py-1.5 text-xs font-bold ${
                previewMode === "mobile" ? "bg-[#F97316] text-white" : "bg-slate-100 text-slate-600 dark:bg-slate-800 dark:text-slate-300"
              }`}
            >
              <Smartphone className="h-3.5 w-3.5" /> Mobile Preview
            </button>
            <button
              type="button"
              onClick={onClose}
              className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-700"
            >
              <X className="h-5 w-5" />
            </button>
          </div>
        </div>

        {/* Body */}
        <div className="flex-1 overflow-y-auto p-6">
          {previewMode !== "edit" ? (
            <div className="flex justify-center bg-slate-100 py-6 dark:bg-slate-950 rounded-2xl">
              <div
                className={`overflow-hidden rounded-2xl border border-slate-200 bg-white p-6 shadow-md dark:border-slate-800 dark:bg-slate-900 ${
                  previewMode === "mobile" ? "w-[375px]" : "w-full max-w-3xl"
                }`}
              >
                <span className="inline-flex items-center gap-1 rounded bg-orange-100 px-2 py-0.5 text-[10px] font-bold uppercase text-[#F97316]">
                  <Eye className="h-3 w-3" /> {previewMode} Preview • {categorySlug}
                </span>
                <h1 className="mt-2 font-display text-2xl font-black text-[#0F172A] dark:text-white">
                  {title || "Untitled Article"}
                </h1>
                <p className="mt-2 text-sm text-slate-600 dark:text-slate-400">{subtitle}</p>
                {featuredImage && (
                  <img
                    src={featuredImage}
                    alt={title}
                    className="mt-4 aspect-[16/9] w-full rounded-xl object-cover"
                  />
                )}
                <p className="mt-4 text-sm leading-relaxed text-slate-700 dark:text-slate-300">
                  {introduction}
                </p>
                <div className="mt-6 space-y-4">
                  {[...items]
                    .sort((a, b) => b.number - a.number)
                    .map((it, idx) => (
                      <div key={idx} className="rounded-xl border border-slate-200 p-4 dark:border-slate-800">
                        <span className="inline-block rounded bg-[#F97316] px-2 py-0.5 text-xs font-black text-white">
                          #{it.number}
                        </span>
                        <h3 className="mt-1 font-display text-base font-bold">{it.title}</h3>
                        <p className="mt-1 text-xs text-slate-600 dark:text-slate-400">{it.description}</p>
                      </div>
                    ))}
                </div>
              </div>
            </div>
          ) : (
            <form id="article-editor-form" onSubmit={handleSave} className="space-y-6">
              <div className="grid gap-4 sm:grid-cols-2">
                <div className="sm:col-span-2">
                  <label className="mb-1 block text-xs font-bold uppercase text-slate-500">Title *</label>
                  <input
                    type="text"
                    required
                    value={title}
                    onChange={(e) => setTitle(e.target.value)}
                    className="w-full rounded-xl border border-slate-200 bg-slate-50 px-4 py-2.5 text-sm dark:border-slate-700 dark:bg-slate-800"
                  />
                </div>
                <div className="sm:col-span-2">
                  <label className="mb-1 block text-xs font-bold uppercase text-slate-500">Subtitle</label>
                  <input
                    type="text"
                    value={subtitle}
                    onChange={(e) => setSubtitle(e.target.value)}
                    className="w-full rounded-xl border border-slate-200 bg-slate-50 px-4 py-2.5 text-sm dark:border-slate-700 dark:bg-slate-800"
                  />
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
                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="mb-1 block text-xs font-bold uppercase text-slate-500">Format</label>
                    <select
                      value={articleType}
                      onChange={(e) => setArticleType(e.target.value)}
                      className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2.5 text-sm dark:border-slate-700 dark:bg-slate-800"
                    >
                      <option value="top_10">Top 10</option>
                      <option value="top_20">Top 20</option>
                      <option value="ranked_list">Ranked List</option>
                      <option value="comparison">Comparison</option>
                      <option value="facts">Facts</option>
                      <option value="explainer">Explainer</option>
                      <option value="discovery">Discovery</option>
                      <option value="editorial">Editorial</option>
                    </select>
                  </div>
                  <div>
                    <label className="mb-1 block text-xs font-bold uppercase text-slate-500">Status</label>
                    <select
                      value={statusVal}
                      onChange={(e) => setStatusVal(e.target.value)}
                      className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2.5 text-sm dark:border-slate-700 dark:bg-slate-800"
                    >
                      <option value="draft">Draft</option>
                      <option value="under_review">Under Review</option>
                      <option value="approved">Approved</option>
                      <option value="published">Published</option>
                      <option value="archived">Archived</option>
                    </select>
                  </div>
                </div>
                <div>
                  <label className="mb-1 block text-xs font-bold uppercase text-slate-500">Featured Image URL</label>
                  <input
                    type="url"
                    value={featuredImage}
                    onChange={(e) => setFeaturedImage(e.target.value)}
                    placeholder="https://images.unsplash.com/..."
                    className="w-full rounded-xl border border-slate-200 bg-slate-50 px-4 py-2.5 text-sm dark:border-slate-700 dark:bg-slate-800"
                  />
                </div>
                <div>
                  <label className="mb-1 block text-xs font-bold uppercase text-slate-500">Tags (comma-separated)</label>
                  <input
                    type="text"
                    value={tagsCsv}
                    onChange={(e) => setTagsCsv(e.target.value)}
                    placeholder="Nigeria, Technology, Top 10"
                    className="w-full rounded-xl border border-slate-200 bg-slate-50 px-4 py-2.5 text-sm dark:border-slate-700 dark:bg-slate-800"
                  />
                </div>
                <div className="sm:col-span-2">
                  <label className="mb-1 block text-xs font-bold uppercase text-slate-500">Introduction</label>
                  <textarea
                    rows={3}
                    value={introduction}
                    onChange={(e) => setIntroduction(e.target.value)}
                    className="w-full rounded-xl border border-slate-200 bg-slate-50 px-4 py-2.5 text-sm dark:border-slate-700 dark:bg-slate-800"
                  />
                </div>
                <div className="sm:col-span-2">
                  <label className="mb-1 block text-xs font-bold uppercase text-slate-500">Ranking Criteria &amp; Methodology</label>
                  <textarea
                    rows={2}
                    value={rankingCriteria}
                    onChange={(e) => setRankingCriteria(e.target.value)}
                    className="w-full rounded-xl border border-slate-200 bg-slate-50 px-4 py-2.5 text-sm dark:border-slate-700 dark:bg-slate-800"
                  />
                </div>
              </div>

              {/* Ranking Items */}
              <div className="space-y-3 rounded-2xl border border-slate-200 p-4 dark:border-slate-800">
                <div className="flex items-center justify-between">
                  <h3 className="font-display text-sm font-black uppercase text-[#0F172A] dark:text-white">
                    Ranking Entries ({items.length})
                  </h3>
                  <button
                    type="button"
                    onClick={addItem}
                    className="inline-flex items-center gap-1 rounded-lg bg-[#F97316] px-3 py-1.5 text-xs font-bold text-white"
                  >
                    <Plus className="h-3.5 w-3.5" /> Add Rank Entry
                  </button>
                </div>

                <div className="space-y-3">
                  {items.map((it, idx) => (
                    <div
                      key={idx}
                      className="rounded-xl border border-slate-200 bg-slate-50/70 p-3.5 dark:border-slate-700 dark:bg-slate-800/50"
                    >
                      <div className="grid gap-3 sm:grid-cols-12">
                        <div className="sm:col-span-2">
                          <label className="text-[10px] font-bold uppercase text-slate-500">Rank #</label>
                          <input
                            type="number"
                            min={1}
                            max={50}
                            value={it.number}
                            onChange={(e) => updateItem(idx, { number: Number(e.target.value) })}
                            className="w-full rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-sm font-bold dark:border-slate-700 dark:bg-slate-900"
                          />
                        </div>
                        <div className="sm:col-span-9">
                          <label className="text-[10px] font-bold uppercase text-slate-500">Ranked Subject Title</label>
                          <input
                            type="text"
                            value={it.title}
                            onChange={(e) => updateItem(idx, { title: e.target.value })}
                            className="w-full rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-sm dark:border-slate-700 dark:bg-slate-900"
                          />
                        </div>
                        <div className="flex items-end justify-end sm:col-span-1">
                          <button
                            type="button"
                            onClick={() => setItems(items.filter((_, i) => i !== idx))}
                            className="rounded-lg p-2 text-red-500 hover:bg-red-50"
                          >
                            <Trash2 className="h-4 w-4" />
                          </button>
                        </div>
                        <div className="sm:col-span-12">
                          <textarea
                            rows={2}
                            value={it.description}
                            onChange={(e) => updateItem(idx, { description: e.target.value })}
                            placeholder="Detailed explanation..."
                            className="w-full rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs dark:border-slate-700 dark:bg-slate-900"
                          />
                        </div>
                        <div className="sm:col-span-6">
                          <input
                            type="text"
                            value={it.source_name}
                            onChange={(e) => updateItem(idx, { source_name: e.target.value })}
                            placeholder="Source publisher name"
                            className="w-full rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs dark:border-slate-700 dark:bg-slate-900"
                          />
                        </div>
                        <div className="sm:col-span-6">
                          <input
                            type="url"
                            value={it.source}
                            onChange={(e) => updateItem(idx, { source: e.target.value })}
                            placeholder="Reference URL (https://...)"
                            className="w-full rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs dark:border-slate-700 dark:bg-slate-900"
                          />
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              {/* SEO Metadata */}
              <div className="grid gap-4 rounded-2xl border border-slate-200 p-4 dark:border-slate-800 sm:grid-cols-2">
                <div>
                  <label className="mb-1 block text-xs font-bold uppercase text-slate-500">SEO Title</label>
                  <input
                    type="text"
                    value={seoTitle}
                    onChange={(e) => setSeoTitle(e.target.value)}
                    className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-xs dark:border-slate-700 dark:bg-slate-800"
                  />
                </div>
                <div>
                  <label className="mb-1 block text-xs font-bold uppercase text-slate-500">Meta Description</label>
                  <input
                    type="text"
                    value={metaDescription}
                    onChange={(e) => setMetaDescription(e.target.value)}
                    className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-xs dark:border-slate-700 dark:bg-slate-800"
                  />
                </div>
                <div className="sm:col-span-2">
                  <label className="mb-1 block text-xs font-bold uppercase text-slate-500">Conclusion</label>
                  <textarea
                    rows={2}
                    value={conclusion}
                    onChange={(e) => setConclusion(e.target.value)}
                    className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-xs dark:border-slate-700 dark:bg-slate-800"
                  />
                </div>
              </div>

              {error && <p className="text-xs font-bold text-red-600">{error}</p>}
            </form>
          )}
        </div>

        {/* Footer */}
        <div className="flex items-center justify-between border-t border-slate-200 px-6 py-4 dark:border-slate-800">
          <span className="inline-flex items-center gap-1.5 text-xs text-slate-500">
            <CheckCircle2 className="h-4 w-4 text-[#16A34A]" /> Every save records a revision snapshot.
          </span>
          <div className="flex gap-2">
            <button
              type="button"
              onClick={onClose}
              className="rounded-xl border border-slate-200 px-4 py-2 text-xs font-bold text-slate-700 dark:border-slate-700 dark:text-slate-300"
            >
              Cancel
            </button>
            <button
              type="submit"
              form="article-editor-form"
              disabled={saving}
              className="inline-flex items-center gap-1.5 rounded-xl bg-[#F97316] px-5 py-2 text-xs font-bold text-white hover:bg-[#EA580C] disabled:opacity-60"
            >
              <Save className="h-3.5 w-3.5" /> {saving ? "Saving..." : "Save Article"}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
