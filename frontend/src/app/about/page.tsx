import React from "react";
import { EditorialPageShell } from "@/components/layout/EditorialPageShell";

export const metadata = { title: "About TENUPS" };

export default function AboutPage() {
  return (
    <EditorialPageShell
      eyebrow="About Us"
      title="TENUPS — The World, Ranked."
      subtitle="A modern global digital media, Top 10 ranking, and discovery publication with strong representation of Africa and Nigeria."
    >
      <p>
        TENUPS publishes researched Top 10 lists, rankings, discoveries, comparisons,
        and explainers across World Affairs, Africa, Nigeria, Technology, Business,
        Entertainment, Sports, Science, History, and Lifestyle.
      </p>
      <p>
        Built on an API-first, modular editorial platform, TENUPS combines rigorous
        human editorial oversight with modern AI research tools — ensuring every
        published ranking includes transparent methodology and verifiable sources.
      </p>
    </EditorialPageShell>
  );
}
