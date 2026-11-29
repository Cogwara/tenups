"use client";

import React, { useState } from "react";
import {
  Bookmark,
  Check,
  ExternalLink,
  Flag,
  Heart,
  MessageSquare,
  Share2,
  ThumbsUp,
} from "lucide-react";
import { apiFetch, formatDate } from "@/lib/api";
import { useAuthStore } from "@/store/useAuthStore";
import type { ArticleDetail, CommentItem } from "@/types/tenups";

interface Props {
  article: ArticleDetail;
  initialComments: CommentItem[];
}

export function ArticleInteractiveClient({ article, initialComments }: Props) {
  const { accessToken, user } = useAuthStore();
  const [likes, setLikes] = useState(article.likes);
  const [liked, setLiked] = useState(article.is_liked);
  const [saved, setSaved] = useState(article.is_saved);
  const [shares, setShares] = useState(article.shares);
  const [copied, setCopied] = useState(false);

  // Reader Poll Voting state (separate from editorial ranking)
  const [votedItemId, setVotedItemId] = useState<string | null>(
    article.user_voted_item_id
  );
  const [voteCounts, setVoteCounts] = useState<Record<string, number>>(() => {
    const map: Record<string, number> = {};
    for (const item of article.ranking_items) {
      map[item.id] = item.reader_votes_count || 0;
    }
    return map;
  });
  const [voteMsg, setVoteMsg] = useState("");

  // Comments & Corrections state
  const [comments, setComments] = useState<CommentItem[]>(initialComments);
  const [commentBody, setCommentBody] = useState("");
  const [guestName, setGuestName] = useState("");
  const [isCorrection, setIsCorrection] = useState(false);
  const [commentMsg, setCommentMsg] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const handleLike = async () => {
    if (!accessToken) {
      alert("Sign in to like articles on TENUPS.");
      return;
    }
    try {
      const res = await apiFetch<{ liked: boolean; likes: number }>(
        `/articles/${article.id}/like/`,
        { method: "POST", token: accessToken }
      );
      setLiked(res.liked);
      setLikes(res.likes);
    } catch (e) {
      console.error(e);
    }
  };

  const handleSave = async () => {
    if (!accessToken) {
      alert("Sign in to save articles to your reading list.");
      return;
    }
    try {
      if (saved) {
        await apiFetch(`/reader/saved/${article.id}/`, {
          method: "DELETE",
          token: accessToken,
        });
        setSaved(false);
      } else {
        await apiFetch("/reader/saved/", {
          method: "POST",
          token: accessToken,
          body: JSON.stringify({ article_id: article.id }),
        });
        setSaved(true);
      }
    } catch (e) {
      console.error(e);
    }
  };

  const handleShare = async (platform: string) => {
    const url = typeof window !== "undefined" ? window.location.href : "";
    if (platform === "copy" && navigator.clipboard) {
      await navigator.clipboard.writeText(url);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } else if (platform === "x") {
      window.open(
        `https://twitter.com/intent/tweet?text=${encodeURIComponent(article.title)}&url=${encodeURIComponent(url)}`,
        "_blank"
      );
    } else if (platform === "whatsapp") {
      window.open(
        `https://wa.me/?text=${encodeURIComponent(`${article.title} ${url}`)}`,
        "_blank"
      );
    }
    try {
      const res = await apiFetch<{ shares: number }>(
        `/articles/${article.id}/share/`,
        { method: "POST", body: JSON.stringify({ platform }) }
      );
      setShares(res.shares);
    } catch {
      // Ignore network errors on share counter
    }
  };

  const handleVote = async (rankingItemId: string) => {
    setVoteMsg("");
    try {
      const res = await apiFetch<{ item_votes: number; notice: string }>(
        "/reader/votes/",
        {
          method: "POST",
          token: accessToken,
          body: JSON.stringify({
            article_id: article.id,
            ranking_item_id: rankingItemId,
          }),
        }
      );
      setVotedItemId(rankingItemId);
      setVoteCounts((prev) => ({ ...prev, [rankingItemId]: res.item_votes }));
      setVoteMsg(res.notice);
    } catch (err) {
      setVoteMsg(err instanceof Error ? err.message : "Could not record vote.");
    }
  };

  const handleAffiliateClick = async (slug: string, fallbackUrl?: string) => {
    try {
      const res = await apiFetch<{ destination_url: string }>(
        `/monetisation/affiliates/${slug}/click/`,
        { method: "POST" }
      );
      window.open(res.destination_url, "_blank", "noopener,noreferrer");
    } catch {
      if (fallbackUrl) window.open(fallbackUrl, "_blank", "noopener,noreferrer");
    }
  };

  const handleCommentSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!commentBody.trim()) return;
    setSubmitting(true);
    setCommentMsg("");
    try {
      const created = await apiFetch<CommentItem>(
        `/articles/${article.id}/comments/`,
        {
          method: "POST",
          token: accessToken,
          body: JSON.stringify({
            body: commentBody.trim(),
            guest_name: user ? "" : guestName.trim(),
            is_correction_feedback: isCorrection,
          }),
        }
      );
      if (isCorrection) {
        setCommentMsg(
          "Thank you! Your correction/feedback has been sent to our editorial desk."
        );
      } else {
        setComments((prev) => [created, ...prev]);
        setCommentMsg("Comment posted!");
      }
      setCommentBody("");
      setIsCorrection(false);
    } catch (err) {
      setCommentMsg(err instanceof Error ? err.message : "Failed to submit.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-12">
      {/* Engagement Action Bar */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-slate-200 bg-white px-5 py-3.5 shadow-sm dark:border-slate-800 dark:bg-slate-900">
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={handleLike}
            className={`inline-flex items-center gap-1.5 rounded-xl px-3.5 py-2 text-xs font-bold transition ${
              liked
                ? "bg-red-50 text-red-600 dark:bg-red-950/40"
                : "bg-slate-100 text-slate-700 hover:bg-slate-200 dark:bg-slate-800 dark:text-slate-200"
            }`}
          >
            <Heart className={`h-4 w-4 ${liked ? "fill-current" : ""}`} />
            {likes} Likes
          </button>
          <button
            type="button"
            onClick={handleSave}
            className={`inline-flex items-center gap-1.5 rounded-xl px-3.5 py-2 text-xs font-bold transition ${
              saved
                ? "bg-orange-50 text-[#F97316] dark:bg-orange-950/40"
                : "bg-slate-100 text-slate-700 hover:bg-slate-200 dark:bg-slate-800 dark:text-slate-200"
            }`}
          >
            <Bookmark className={`h-4 w-4 ${saved ? "fill-current" : ""}`} />
            {saved ? "Saved" : "Save"}
          </button>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <span className="text-xs text-slate-500">{shares} shares</span>
          <button
            type="button"
            onClick={() => handleShare("x")}
            className="rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-semibold hover:bg-slate-50 dark:border-slate-700 dark:hover:bg-slate-800"
          >
            Share on X
          </button>
          <button
            type="button"
            onClick={() => handleShare("whatsapp")}
            className="rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-semibold hover:bg-slate-50 dark:border-slate-700 dark:hover:bg-slate-800"
          >
            WhatsApp
          </button>
          <button
            type="button"
            onClick={() => handleShare("copy")}
            className="inline-flex items-center gap-1 rounded-lg bg-[#0F172A] px-3 py-1.5 text-xs font-semibold text-white hover:bg-slate-800 dark:bg-[#F97316]"
          >
            {copied ? <Check className="h-3.5 w-3.5" /> : <Share2 className="h-3.5 w-3.5" />}
            {copied ? "Copied!" : "Copy Link"}
          </button>
        </div>
      </div>

      {/* Reader Poll Voting (Strictly Separated from TENUPS Editorial Ranking) */}
      {article.allow_reader_voting && article.ranking_items.length > 0 && (
        <section className="rounded-3xl border-2 border-orange-200 bg-orange-50/50 p-6 dark:border-orange-900/50 dark:bg-orange-950/20">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <span className="rounded-full bg-[#F97316] px-2.5 py-0.5 text-[10px] font-bold uppercase tracking-wider text-white">
                Reader Poll — Separate from Editorial Ranking
              </span>
              <h3 className="mt-2 font-display text-xl font-black text-[#0F172A] dark:text-white">
                Which entry deserves your #1 Reader Vote?
              </h3>
            </div>
          </div>
          <p className="mt-1 text-xs text-slate-600 dark:text-slate-400">
            TENUPS editorial rankings are independently researched. Cast one
            reader vote below to see how the community ranks these entries.
          </p>

          <div className="mt-4 grid gap-2.5 sm:grid-cols-2">
            {[...article.ranking_items]
              .sort((a, b) => a.number - b.number)
              .map((item) => {
                const isSelected = votedItemId === item.id;
                return (
                  <button
                    key={item.id}
                    type="button"
                    disabled={Boolean(votedItemId)}
                    onClick={() => handleVote(item.id)}
                    className={`flex items-center justify-between rounded-xl border px-4 py-3 text-left text-sm transition ${
                      isSelected
                        ? "border-[#F97316] bg-white font-bold text-[#0F172A] shadow-sm dark:bg-slate-900 dark:text-white"
                        : "border-slate-200 bg-white/80 hover:border-[#F97316] dark:border-slate-800 dark:bg-slate-900/70"
                    } disabled:cursor-default`}
                  >
                    <span className="truncate pr-3">
                      <strong className="mr-2 text-[#F97316]">#{item.number}</strong>
                      {item.title}
                    </span>
                    <span className="inline-flex shrink-0 items-center gap-1 rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-bold text-slate-700 dark:bg-slate-800 dark:text-slate-300">
                      <ThumbsUp className="h-3 w-3" /> {voteCounts[item.id] ?? 0}
                    </span>
                  </button>
                );
              })}
          </div>
          {voteMsg && (
            <p className="mt-3 text-xs font-semibold text-[#F97316]">{voteMsg}</p>
          )}
        </section>
      )}

      {/* Affiliate Recommendations (with mandatory disclosure) */}
      {article.affiliate_links && article.affiliate_links.length > 0 && (
        <section className="rounded-2xl border border-slate-200 bg-white p-6 dark:border-slate-800 dark:bg-slate-900">
          <p className="text-[11px] font-bold uppercase tracking-wider text-slate-500">
            Recommended Resources • Affiliate Disclosure
          </p>
          <div className="mt-3 space-y-3">
            {article.affiliate_links.map((aff) => (
              <div
                key={aff.id}
                className="flex flex-col justify-between gap-4 rounded-xl bg-slate-50 p-4 dark:bg-slate-800/60 sm:flex-row sm:items-center"
              >
                <div>
                  <h4 className="font-display text-base font-bold text-slate-900 dark:text-white">
                    {aff.product_name}
                  </h4>
                  <p className="text-xs text-slate-600 dark:text-slate-400">
                    {aff.description} • {aff.merchant}{" "}
                    {aff.price_display && `(${aff.price_display})`}
                  </p>
                  <p className="mt-1 text-[11px] italic text-slate-500">
                    {aff.disclosure_text}
                  </p>
                </div>
                <button
                  type="button"
                  onClick={() => handleAffiliateClick(aff.slug)}
                  className="inline-flex shrink-0 items-center gap-1.5 rounded-xl bg-[#0F172A] px-4 py-2 text-xs font-bold text-white hover:bg-[#F97316]"
                >
                  Explore <ExternalLink className="h-3.5 w-3.5" />
                </button>
              </div>
            ))}
          </div>
        </section>
      )}

      {/* Comments & Editorial Correction Form */}
      {article.allow_comments && (
        <section
          id="comments"
          className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900"
        >
          <div className="mb-5 flex flex-wrap items-center justify-between gap-2">
            <h3 className="flex items-center gap-2 font-display text-xl font-black text-[#0F172A] dark:text-white">
              <MessageSquare className="h-5 w-5 text-[#F97316]" />
              Reader Discussion ({comments.length})
            </h3>
            <button
              type="button"
              onClick={() => setIsCorrection(!isCorrection)}
              className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold ${
                isCorrection
                  ? "bg-amber-100 text-amber-800 dark:bg-amber-950/60 dark:text-amber-300"
                  : "bg-slate-100 text-slate-600 hover:bg-slate-200 dark:bg-slate-800 dark:text-slate-300"
              }`}
            >
              <Flag className="h-3.5 w-3.5" />
              {isCorrection ? "Submitting Editorial Correction" : "Report Error / Correction"}
            </button>
          </div>

          <form onSubmit={handleCommentSubmit} className="space-y-3">
            {!user && (
              <input
                type="text"
                required
                value={guestName}
                onChange={(e) => setGuestName(e.target.value)}
                placeholder="Your display name"
                className="w-full rounded-xl border border-slate-200 bg-slate-50 px-4 py-2.5 text-sm dark:border-slate-700 dark:bg-slate-800"
              />
            )}
            <textarea
              required
              rows={3}
              value={commentBody}
              onChange={(e) => setCommentBody(e.target.value)}
              placeholder={
                isCorrection
                  ? "Describe the factual correction or source update for our editors..."
                  : "Share your thoughts on this ranking..."
              }
              className="w-full rounded-xl border border-slate-200 bg-slate-50 px-4 py-3 text-sm focus:border-[#F97316] focus:outline-none dark:border-slate-700 dark:bg-slate-800"
            />
            <div className="flex items-center justify-between gap-3">
              {commentMsg ? (
                <span className="text-xs font-semibold text-emerald-600 dark:text-emerald-400">
                  {commentMsg}
                </span>
              ) : (
                <span className="text-xs text-slate-500">
                  Be respectful and fact-focused.
                </span>
              )}
              <button
                type="submit"
                disabled={submitting}
                className="rounded-xl bg-[#F97316] px-5 py-2.5 text-xs font-bold text-white hover:bg-[#EA580C] disabled:opacity-60"
              >
                {submitting
                  ? "Posting..."
                  : isCorrection
                  ? "Submit Correction"
                  : "Post Comment"}
              </button>
            </div>
          </form>

          <div className="mt-6 space-y-4 divide-y divide-slate-100 dark:divide-slate-800">
            {comments.map((c) => (
              <div key={c.id} className="pt-4 first:pt-0">
                <div className="flex items-center justify-between text-xs">
                  <span className="font-bold text-slate-900 dark:text-white">
                    {c.author_name}
                  </span>
                  <span className="text-slate-400">{formatDate(c.created_at)}</span>
                </div>
                <p className="mt-1.5 text-sm leading-relaxed text-slate-700 dark:text-slate-300">
                  {c.body}
                </p>
              </div>
            ))}
            {comments.length === 0 && (
              <p className="py-4 text-center text-sm text-slate-500">
                No comments yet. Start the conversation!
              </p>
            )}
          </div>
        </section>
      )}
    </div>
  );
}
