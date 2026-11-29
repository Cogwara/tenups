import React from "react";
import Link from "next/link";
import { EditorialPageShell } from "@/components/layout/EditorialPageShell";

export const metadata = { title: "Contact TENUPS" };

export default function ContactPage() {
  return (
    <EditorialPageShell
      eyebrow="Get in Touch"
      title="Contact Our Newsroom"
      subtitle="Reach TENUPS for editorial inquiries, factual corrections, press kits, or partnerships."
    >
      <div className="grid gap-4 sm:grid-cols-2">
        <div className="rounded-2xl bg-slate-50 p-5 dark:bg-slate-800">
          <h2 className="font-display text-base font-bold text-[#0F172A] dark:text-white">Editorial Desk</h2>
          <p className="mt-1 text-xs text-slate-500">editorial@tenups.com</p>
          <p className="mt-2 text-xs">Story pitches, source verification, and corrections.</p>
        </div>
        <div className="rounded-2xl bg-slate-50 p-5 dark:bg-slate-800">
          <h2 className="font-display text-base font-bold text-[#0F172A] dark:text-white">Partnerships &amp; Ads</h2>
          <p className="mt-1 text-xs text-slate-500">partners@tenups.com</p>
          <p className="mt-2 text-xs">Display sponsorships, newsletter campaigns, and brand spotlights.</p>
        </div>
      </div>
      <p>
        Want to suggest a Top 10 ranking?{" "}
        <Link href="/suggest-a-topic" className="font-bold text-[#F97316] underline">
          Use our Topic Suggestion form →
        </Link>
      </p>
    </EditorialPageShell>
  );
}
