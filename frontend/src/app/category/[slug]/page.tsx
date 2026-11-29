import React from "react";
import Link from "next/link";
import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { apiFetch } from "@/lib/api";
import type { ArticleSummary, Category, PaginatedResponse } from "@/types/tenups";
import { ArticleCard } from "@/components/editorial/ArticleCard";
import { NewsletterBox } from "@/components/editorial/NewsletterBox";

export const dynamic = "force-dynamic";

export async function generateMetadata({
  params,
}: {
  params: Promise<{ slug: string }>;
}): Promise<Metadata> {
  const { slug } = await params;
  try {
    const cat = await apiFetch<Category>(`/categories/${slug}/`);
    return {
      title: cat.meta_title || `${cat.name} Top 10 Lists & Rankings`,
      description: cat.meta_description || cat.description,
    };
  } catch {
    return { title: "Category" };
  }
}

export default async function CategoryPage({
  params,
  searchParams,
}: {
  params: Promise<{ slug: string }>;
  searchParams: Promise<{ sort?: string; page?: string; article_type?: string }>;
}) {
  const { slug } = await params;
  const sp = await searchParams;
  const sort = sp.sort || "latest";
  const page = sp.page || "1";
  const articleType = sp.article_type || "";

  let category: Category;
  try {
    category = await apiFetch<Category>(`/categories/${slug}/`);
  } catch {
    notFound();
  }

  const qs = new URLSearchParams({ sort, page });
  if (articleType) qs.set("article_type", articleType);

  const articlesRes = await apiFetch<PaginatedResponse<ArticleSummary>>(
    `/categories/${slug}/articles/?${qs.toString()}`
  ).catch(() => ({
    count: 0,
    total_pages: 1,
    current_page: 1,
    page_size: 12,
    next: null,
    previous: null,
    results: [],
  }));

  const articles = articlesRes.results || [];
  const featured = articles[0];

  return (
    <div className="mx-auto max-w-7xl space-y-12 px-4 py-8">
      {/* Category Banner */}
      <section className="relative overflow-hidden rounded-3xl bg-[#0F172A] px-6 py-12 text-white sm:px-12">
        {category.cover_image_url && (
          <img
            src={category.cover_image_url}
            alt={category.name}
            className="absolute inset-0 h-full w-full object-cover opacity-25"
          />
        )}
        <div className="relative max-w-2xl">
          <span
            className="inline-block rounded-md px-3 py-1 text-xs font-extrabold uppercase tracking-wider text-white"
            style={{ backgroundColor: category.color || "#F97316" }}
          >
            TENUPS Category
          </span>
          <h1 className="mt-3 font-display text-4xl font-black sm:text-5xl">
            {category.name}
          </h1>
          <p className="mt-3 text-base text-slate-200">{category.description}</p>
        </div>
      </section>

      {/* Filters Bar */}
      <div className="flex flex-wrap items-center justify-between gap-4 border-b border-slate-200 pb-4 dark:border-slate-800">
        <div className="flex items-center gap-2">
          {[
            { key: "latest", label: "Latest" },
            { key: "trending", label: "Trending" },
            { key: "popular", label: "Popular" },
          ].map((tab) => (
            <Link
              key={tab.key}
              href={`/category/${slug}?sort=${tab.key}${articleType ? `&article_type=${articleType}` : ""}`}
              className={`rounded-xl px-4 py-2 text-xs font-bold transition ${
                sort === tab.key
                  ? "bg-[#0F172A] text-white dark:bg-[#F97316]"
                  : "bg-slate-100 text-slate-700 hover:bg-slate-200 dark:bg-slate-800 dark:text-slate-300"
              }`}
            >
              {tab.label}
            </Link>
          ))}
        </div>

        <div className="flex flex-wrap items-center gap-2 text-xs">
          {["", "top_10", "ranked_list", "comparison", "explainer"].map((t) => (
            <Link
              key={t || "all"}
              href={`/category/${slug}?sort=${sort}${t ? `&article_type=${t}` : ""}`}
              className={`rounded-lg px-3 py-1.5 font-semibold ${
                articleType === t
                  ? "bg-orange-100 text-[#F97316] dark:bg-orange-950/40"
                  : "text-slate-600 hover:bg-slate-100 dark:text-slate-400 dark:hover:bg-slate-800"
              }`}
            >
              {t ? t.replace("_", " ").toUpperCase() : "All Formats"}
            </Link>
          ))}
        </div>
      </div>

      {/* Featured Category Article */}
      {featured && (
        <ArticleCard article={featured} variant="horizontal" />
      )}

      {/* Grid */}
      {articles.length > 0 ? (
        <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
          {articles.map((art) => (
            <ArticleCard key={art.id} article={art} />
          ))}
        </div>
      ) : (
        <div className="rounded-3xl border border-slate-200 bg-white p-12 text-center dark:border-slate-800 dark:bg-slate-900">
          <p className="text-slate-600 dark:text-slate-400">
            No published articles in this filter yet.
          </p>
        </div>
      )}

      {/* Pagination */}
      {articlesRes.total_pages > 1 && (
        <div className="flex items-center justify-center gap-2">
          {Array.from({ length: articlesRes.total_pages }, (_, i) => i + 1).map((p) => (
            <Link
              key={p}
              href={`/category/${slug}?sort=${sort}&page=${p}`}
              className={`rounded-lg px-3.5 py-2 text-xs font-bold ${
                p === articlesRes.current_page
                  ? "bg-[#F97316] text-white"
                  : "bg-white text-slate-700 hover:bg-slate-100 dark:bg-slate-800 dark:text-slate-200"
              }`}
            >
              {p}
            </Link>
          ))}
        </div>
      )}

      <NewsletterBox source={`category_${slug}`} />
    </div>
  );
}
