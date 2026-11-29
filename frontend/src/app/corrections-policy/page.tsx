import React from "react";
import { EditorialPageShell } from "@/components/layout/EditorialPageShell";

export const metadata = { title: "Corrections Policy" };

export default function CorrectionsPolicyPage() {
  return (
    <EditorialPageShell
      eyebrow="Accountability"
      title="Corrections Policy"
      subtitle="Accuracy is the cornerstone of trust at TENUPS."
    >
      <p>
        If a factual error, outdated statistic, or broken source link appears in any
        TENUPS ranking, readers can flag it directly via the &quot;Report Error /
        Correction&quot; button on any article page or email editorial@tenups.com.
      </p>
      <p>
        Verified corrections are updated promptly, logged in our article revision
        history, and reflected in the article&apos;s &quot;Last Updated&quot; timestamp.
      </p>
    </EditorialPageShell>
  );
}
