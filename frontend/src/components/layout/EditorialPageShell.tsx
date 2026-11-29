import React from "react";

interface EditorialPageShellProps {
  eyebrow: string;
  title: string;
  subtitle: string;
  children: React.ReactNode;
}

export function EditorialPageShell({
  eyebrow,
  title,
  subtitle,
  children,
}: EditorialPageShellProps) {
  return (
    <div className="mx-auto max-w-4xl px-4 py-12">
      <div className="rounded-3xl border border-slate-200 bg-white p-8 shadow-sm dark:border-slate-800 dark:bg-slate-900 sm:p-12">
        <p className="text-xs font-bold uppercase tracking-[0.2em] text-[#F97316]">
          {eyebrow}
        </p>
        <h1 className="mt-2 font-display text-3xl font-black text-[#0F172A] dark:text-white sm:text-4xl">
          {title}
        </h1>
        <p className="mt-3 text-base text-slate-600 dark:text-slate-400">
          {subtitle}
        </p>
        <div className="mt-8 space-y-6 border-t border-slate-100 pt-8 text-sm leading-7 text-slate-700 dark:border-slate-800 dark:text-slate-300">
          {children}
        </div>
      </div>
    </div>
  );
}
