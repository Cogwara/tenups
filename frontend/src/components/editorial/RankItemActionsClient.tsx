"use client";

import React, { useState } from "react";
import { Check, Share2, ThumbsUp } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { useAuthStore } from "@/store/useAuthStore";

interface Props {
  articleId: string;
  itemId: string;
  itemTitle: string;
  rankNumber: number;
  allowVoting: boolean;
  initialVotes: number;
  initialVotedItemId: string | null;
}

export function RankItemActionsClient({
  articleId,
  itemId,
  itemTitle,
  rankNumber,
  allowVoting,
  initialVotes,
  initialVotedItemId,
}: Props) {
  const { accessToken } = useAuthStore();
  const [votes, setVotes] = useState(initialVotes);
  const [votedId, setVotedId] = useState<string | null>(initialVotedItemId);
  const [busy, setBusy] = useState(false);
  const [copied, setCopied] = useState(false);
  const [feedback, setFeedback] = useState("");

  const isVotedHere = votedId === itemId;

  const handleVote = async () => {
    if (votedId || busy) return;
    setBusy(true);
    setFeedback("");
    try {
      await apiFetch("/reader/votes/", {
        method: "POST",
        token: accessToken,
        body: JSON.stringify({
          article_id: articleId,
          ranking_item_id: itemId,
        }),
      });
      setVotedId(itemId);
      setVotes((v) => v + 1);
      setFeedback("Your vote was recorded in the Reader Poll!");
    } catch (err) {
      setFeedback(
        err instanceof Error ? err.message : "Could not record your vote."
      );
    } finally {
      setBusy(false);
    }
  };

  const handleShare = async () => {
    const shareUrl = typeof window !== "undefined" ? window.location.href : "";
    const shareText = `#${rankNumber}: ${itemTitle} — Read full profile on TENUPS`;
    try {
      if (navigator.share) {
        await navigator.share({ title: shareText, url: shareUrl });
      } else if (navigator.clipboard) {
        await navigator.clipboard.writeText(shareUrl);
        setCopied(true);
        setTimeout(() => setCopied(false), 2200);
      }
      apiFetch(`/articles/${articleId}/share/`, {
        method: "POST",
        body: JSON.stringify({ platform: "item_detail_share" }),
      }).catch(() => {});
    } catch {
      // user cancelled native share
    }
  };

  return (
    <div className="space-y-2">
      <div className="flex flex-wrap items-center gap-2.5">
        {allowVoting && (
          <button
            type="button"
            disabled={Boolean(votedId) || busy}
            onClick={handleVote}
            className={`inline-flex items-center gap-2 rounded-full px-4 py-2 text-xs font-bold transition ${
              isVotedHere
                ? "bg-[#16A34A] text-white"
                : "bg-[#F97316] text-white shadow-sm hover:bg-[#EA580C] disabled:opacity-60"
            }`}
          >
            {isVotedHere ? (
              <>
                <Check className="h-3.5 w-3.5" /> Voted #1 ({votes})
              </>
            ) : (
              <>
                <ThumbsUp className="h-3.5 w-3.5" /> Vote #{rankNumber} as Your #1{" "}
                {votes > 0 ? `(${votes})` : ""}
              </>
            )}
          </button>
        )}

        <button
          type="button"
          onClick={handleShare}
          className="glass-pill inline-flex items-center gap-2 rounded-full px-4 py-2 text-xs font-bold text-slate-800 transition hover:border-[#F97316] dark:text-slate-100"
        >
          {copied ? (
            <>
              <Check className="h-3.5 w-3.5 text-[#16A34A]" /> Link Copied
            </>
          ) : (
            <>
              <Share2 className="h-3.5 w-3.5" /> Share Rank #{rankNumber}
            </>
          )}
        </button>
      </div>
      {feedback && (
        <p className="text-xs font-semibold text-[#F97316]">{feedback}</p>
      )}
    </div>
  );
}
