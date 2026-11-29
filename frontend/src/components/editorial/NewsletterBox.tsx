"use client";

import React, { useState } from "react";
import { CheckCircle2, Mail } from "lucide-react";
import { apiFetch } from "@/lib/api";

export function NewsletterBox({ source = "homepage" }: { source?: string }) {
  const [email, setEmail] = useState("");
  const [name, setName] = useState("");
  const [status, setStatus] = useState<"idle" | "loading" | "success" | "error">("idle");
  const [message, setMessage] = useState("");

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!email.trim()) return;
    setStatus("loading");
    try {
      await apiFetch("/newsletter/subscribe/", {
        method: "POST",
        body: JSON.stringify({ email: email.trim(), name: name.trim(), source }),
      });
      setStatus("success");
      setMessage("You're subscribed to TENUPS Weekly — The World, Ranked!");
      setEmail("");
      setName("");
    } catch (err) {
      setStatus("error");
      setMessage(err instanceof Error ? err.message : "Subscription failed.");
    }
  };

  return (
    <section className="relative overflow-hidden rounded-3xl bg-[#0F172A] px-6 py-10 text-white shadow-xl sm:px-12">
      <div className="pointer-events-none absolute -right-20 -top-20 h-64 w-64 rounded-full bg-[#F97316]/20 blur-3xl" />
      <div className="relative mx-auto grid max-w-5xl items-center gap-8 lg:grid-cols-2">
        <div>
          <span className="inline-flex items-center gap-1.5 rounded-full bg-[#F97316]/20 px-3 py-1 text-xs font-bold uppercase tracking-wider text-[#F97316]">
            <Mail className="h-3.5 w-3.5" /> TENUPS Dispatch
          </span>
          <h2 className="mt-3 font-display text-2xl font-black tracking-tight sm:text-3xl">
            Get the World&apos;s Best Top 10 Lists in Your Inbox
          </h2>
          <p className="mt-2 text-sm leading-relaxed text-slate-300">
            Researched global rankings, Africa & Nigeria innovation spotlights,
            and surprising discoveries delivered every week. Unsubscribe anytime.
          </p>
        </div>

        <div>
          {status === "success" ? (
            <div className="flex items-center gap-3 rounded-2xl border border-emerald-500/40 bg-emerald-500/10 p-4 text-emerald-300">
              <CheckCircle2 className="h-6 w-6 shrink-0" />
              <p className="text-sm font-medium">{message}</p>
            </div>
          ) : (
            <form onSubmit={handleSubmit} className="space-y-3">
              <div className="grid gap-3 sm:grid-cols-2">
                <input
                  type="text"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="Your name (optional)"
                  className="rounded-xl border border-slate-700 bg-slate-900/80 px-4 py-3 text-sm text-white placeholder:text-slate-400 focus:border-[#F97316] focus:outline-none"
                />
                <input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="you@example.com"
                  className="rounded-xl border border-slate-700 bg-slate-900/80 px-4 py-3 text-sm text-white placeholder:text-slate-400 focus:border-[#F97316] focus:outline-none"
                />
              </div>
              <button
                type="submit"
                disabled={status === "loading"}
                className="w-full rounded-xl bg-[#F97316] px-6 py-3 text-sm font-bold text-white shadow-lg transition hover:bg-[#EA580C] disabled:opacity-60"
              >
                {status === "loading" ? "Subscribing..." : "Subscribe Free →"}
              </button>
              {status === "error" && (
                <p className="text-xs text-red-400">{message}</p>
              )}
            </form>
          )}
        </div>
      </div>
    </section>
  );
}
