"use client";

import React, { useState } from "react";
import { CheckCircle2, Lightbulb } from "lucide-react";
import { apiFetch } from "@/lib/api";

export default function SuggestTopicPage() {
  const [topic, setTopic] = useState("");
  const [categorySlug, setCategorySlug] = useState("world");
  const [regionFocus, setRegionFocus] = useState("global");
  const [description, setDescription] = useState("");
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [submitted, setSubmitted] = useState(false);
  const [error, setError] = useState("");

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    try {
      await apiFetch("/topics/suggest/", {
        method: "POST",
        body: JSON.stringify({
          topic,
          category_slug: categorySlug,
          region_focus: regionFocus,
          description,
          suggester_name: name,
          suggester_email: email,
        }),
      });
      setSubmitted(true);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to submit topic.");
    }
  };

  return (
    <div className="mx-auto max-w-3xl px-4 py-12">
      <div className="rounded-3xl border border-slate-200 bg-white p-8 shadow-sm dark:border-slate-800 dark:bg-slate-900">
        <div className="flex items-center gap-3">
          <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-orange-100 text-[#F97316] dark:bg-orange-950/50">
            <Lightbulb className="h-5 w-5" />
          </div>
          <div>
            <h1 className="font-display text-2xl font-black text-[#0F172A] dark:text-white">
              Suggest a Top 10 Topic
            </h1>
            <p className="text-xs text-slate-500">
              What should our editorial &amp; research team rank next?
            </p>
          </div>
        </div>

        {submitted ? (
          <div className="mt-8 rounded-2xl border border-emerald-200 bg-emerald-50 p-6 text-center dark:border-emerald-900 dark:bg-emerald-950/30">
            <CheckCircle2 className="mx-auto h-10 w-10 text-[#16A34A]" />
            <h2 className="mt-3 font-display text-lg font-bold text-slate-900 dark:text-white">
              Topic Idea Received!
            </h2>
            <p className="mt-1 text-sm text-slate-600 dark:text-slate-300">
              Our editors review reader pitches weekly in the Topic Discovery queue.
            </p>
          </div>
        ) : (
          <form onSubmit={handleSubmit} className="mt-6 space-y-4">
            <div>
              <label className="mb-1 block text-xs font-bold uppercase text-slate-600 dark:text-slate-400">
                Proposed Top 10 Title *
              </label>
              <input
                type="text"
                required
                value={topic}
                onChange={(e) => setTopic(e.target.value)}
                placeholder="e.g., Top 10 Fastest-Growing Cities in Nigeria"
                className="w-full rounded-xl border border-slate-200 bg-slate-50 px-4 py-3 text-sm dark:border-slate-700 dark:bg-slate-800"
              />
            </div>
            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label className="mb-1 block text-xs font-bold uppercase text-slate-600 dark:text-slate-400">
                  Category
                </label>
                <select
                  value={categorySlug}
                  onChange={(e) => setCategorySlug(e.target.value)}
                  className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-3 text-sm dark:border-slate-700 dark:bg-slate-800"
                >
                  {["world", "africa", "nigeria", "youtube", "forbes", "technology", "business", "entertainment", "sports", "science", "history", "lifestyle"].map((c) => (
                    <option key={c} value={c}>{c.toUpperCase()}</option>
                  ))}
                </select>
              </div>
              <div>
                <label className="mb-1 block text-xs font-bold uppercase text-slate-600 dark:text-slate-400">
                  Regional Focus
                </label>
                <select
                  value={regionFocus}
                  onChange={(e) => setRegionFocus(e.target.value)}
                  className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-3 text-sm dark:border-slate-700 dark:bg-slate-800"
                >
                  <option value="global">Global</option>
                  <option value="africa">Africa</option>
                  <option value="nigeria">Nigeria</option>
                </select>
              </div>
            </div>
            <div>
              <label className="mb-1 block text-xs font-bold uppercase text-slate-600 dark:text-slate-400">
                Why is this interesting / suggested criteria?
              </label>
              <textarea
                rows={4}
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                className="w-full rounded-xl border border-slate-200 bg-slate-50 px-4 py-3 text-sm dark:border-slate-700 dark:bg-slate-800"
              />
            </div>
            <div className="grid gap-4 sm:grid-cols-2">
              <input
                type="text"
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="Your name (optional)"
                className="rounded-xl border border-slate-200 bg-slate-50 px-4 py-3 text-sm dark:border-slate-700 dark:bg-slate-800"
              />
              <input
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="Your email (optional)"
                className="rounded-xl border border-slate-200 bg-slate-50 px-4 py-3 text-sm dark:border-slate-700 dark:bg-slate-800"
              />
            </div>
            {error && <p className="text-xs font-semibold text-red-600">{error}</p>}
            <button
              type="submit"
              className="w-full rounded-xl bg-[#F97316] py-3 text-sm font-bold text-white hover:bg-[#EA580C]"
            >
              Submit Topic Suggestion
            </button>
          </form>
        )}
      </div>
    </div>
  );
}
