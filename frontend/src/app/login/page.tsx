"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { apiFetch } from "@/lib/api";
import { useAuthStore } from "@/store/useAuthStore";
import type { UserSession } from "@/types/tenups";
import { TenupsLogo } from "@/components/brand/TenupsLogo";

export default function LoginPage() {
  const router = useRouter();
  const setSession = useAuthStore((s) => s.setSession);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const res = await apiFetch<{
        user: UserSession;
        tokens: { access: string; refresh: string };
      }>("/auth/login/", {
        method: "POST",
        body: JSON.stringify({ email, password }),
      });
      setSession(res.user, res.tokens.access, res.tokens.refresh);
      if (["super_admin", "administrator", "editor", "author"].includes(res.user.role_slug)) {
        router.push("/admin");
      } else {
        router.push("/profile");
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Invalid credentials.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="mx-auto max-w-md px-4 py-16">
      <div className="rounded-3xl border border-slate-200 bg-white p-8 shadow-sm dark:border-slate-800 dark:bg-slate-900">
        <div className="mb-6 flex justify-center">
          <TenupsLogo size="lg" showTagline />
        </div>
        <h1 className="text-center font-display text-2xl font-black text-[#0F172A] dark:text-white">
          Sign In to TENUPS
        </h1>

        <form onSubmit={handleLogin} className="mt-6 space-y-4">
          <input
            type="email"
            required
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="Email address"
            className="w-full rounded-xl border border-slate-200 bg-slate-50 px-4 py-3 text-sm dark:border-slate-700 dark:bg-slate-800"
          />
          <input
            type="password"
            required
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            placeholder="Password"
            className="w-full rounded-xl border border-slate-200 bg-slate-50 px-4 py-3 text-sm dark:border-slate-700 dark:bg-slate-800"
          />
          {error && <p className="text-xs font-semibold text-red-600">{error}</p>}
          <button
            type="submit"
            disabled={loading}
            className="w-full rounded-xl bg-[#0F172A] py-3 text-sm font-bold text-white hover:bg-[#F97316] disabled:opacity-60 dark:bg-[#F97316]"
          >
            {loading ? "Signing in..." : "Sign In"}
          </button>
        </form>

        <p className="mt-6 text-center text-xs text-slate-500">
          New to TENUPS?{" "}
          <Link href="/register" className="font-bold text-[#F97316] hover:underline">
            Create free reader account
          </Link>
        </p>
      </div>
    </div>
  );
}
