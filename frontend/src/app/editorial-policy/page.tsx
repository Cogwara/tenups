import React from "react";
import { EditorialPageShell } from "@/components/layout/EditorialPageShell";

export const metadata = { title: "Editorial & AI Policy" };

export default function EditorialPolicyPage() {
  return (
    <EditorialPageShell
      eyebrow="Editorial Standards"
      title="Editorial & AI Transparency Policy"
      subtitle="How TENUPS researches, ranks, fact-checks, and publishes stories."
    >
      <h2 className="font-display text-lg font-bold text-[#0F172A] dark:text-white">
        1. Evidence-First Rankings
      </h2>
      <p>
        Every TENUPS Top 10 list discloses its ranking criteria and links supporting
        entries to authoritative primary sources whenever publicly available.
      </p>
      <h2 className="font-display text-lg font-bold text-[#0F172A] dark:text-white">
        2. Human-in-the-Loop AI Assistance
      </h2>
      <p>
        TENUPS uses AI editorial tools exclusively for topic brainstorming, research
        structuring, and draft assistance. AI-generated drafts are NEVER automatically
        published; every article requires human editorial fact-checking and approval.
      </p>
      <h2 className="font-display text-lg font-bold text-[#0F172A] dark:text-white">
        3. Editorial Rankings vs. Reader Polls
      </h2>
      <p>
        Reader polls are clearly labeled and strictly separated from TENUPS&apos;s
        editorial rankings.
      </p>
    </EditorialPageShell>
  );
}
