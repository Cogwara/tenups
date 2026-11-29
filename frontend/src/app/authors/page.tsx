import React from "react";
import { MapPin } from "lucide-react";
import { apiFetch } from "@/lib/api";
import type { AuthorPublic, PaginatedResponse } from "@/types/tenups";

export const dynamic = "force-dynamic";

export default async function AuthorsPage() {
  const res = await apiFetch<PaginatedResponse<AuthorPublic> | AuthorPublic[]>("/authors/").catch(() => []);
  const authors = Array.isArray(res) ? res : res.results || [];

  return (
    <div className="mx-auto max-w-7xl space-y-8 px-4 py-10">
      <div>
        <p className="text-xs font-bold uppercase tracking-widest text-[#F97316]">
          TENUPS Newsroom
        </p>
        <h1 className="mt-1 font-display text-3xl font-black text-[#0F172A] dark:text-white sm:text-4xl">
          Meet Our Editors &amp; Researchers
        </h1>
        <p className="mt-2 max-w-2xl text-sm text-slate-600 dark:text-slate-400">
          Every TENUPS ranking is researched, verified, and approved by human editors.
        </p>
      </div>

      <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
        {authors.map((author) => (
          <div
            key={author.id}
            className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900"
          >
            <div className="flex items-center gap-4">
              {author.avatar_url && (
                <img
                  src={author.avatar_url}
                  alt={author.full_name}
                  className="h-14 w-14 rounded-2xl object-cover"
                />
              )}
              <div>
                <h2 className="font-display text-lg font-extrabold text-[#0F172A] dark:text-white">
                  {author.full_name}
                </h2>
                <p className="text-xs font-semibold text-[#F97316]">
                  {author.job_title || "Editorial Contributor"}
                </p>
                {author.location && (
                  <p className="mt-0.5 inline-flex items-center gap-1 text-xs text-slate-500">
                    <MapPin className="h-3 w-3" /> {author.location}
                  </p>
                )}
              </div>
            </div>
            <p className="mt-4 text-sm leading-relaxed text-slate-600 dark:text-slate-400">
              {author.bio || "Researching global, African, and Nigerian Top 10 stories for TENUPS."}
            </p>
            <p className="mt-4 border-t border-slate-100 pt-3 text-xs font-bold text-slate-500 dark:border-slate-800">
              {author.articles_count} Published {author.articles_count === 1 ? "Article" : "Articles"}
            </p>
          </div>
        ))}
      </div>
    </div>
  );
}
