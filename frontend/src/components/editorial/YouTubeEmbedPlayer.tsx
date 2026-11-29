"use client";

import React, { useState } from "react";
import { Play } from "lucide-react";

export function extractYouTubeVideoId(
  url?: string | null,
  stats?: Record<string, string | number> | null
): string | null {
  if (stats && typeof stats.youtube_video_id === "string" && stats.youtube_video_id.trim()) {
    return stats.youtube_video_id.trim();
  }
  if (!url) return null;
  const patterns = [
    /(?:youtube\.com\/watch\?v=|youtu\.be\/|youtube\.com\/embed\/|youtube\.com\/shorts\/)([a-zA-Z0-9_-]{11})/,
  ];
  for (const re of patterns) {
    const m = url.match(re);
    if (m) return m[1];
  }
  return null;
}

interface YouTubeEmbedPlayerProps {
  videoId: string;
  title: string;
  thumbnail?: string;
}

export function YouTubeEmbedPlayer({
  videoId,
  title,
  thumbnail,
}: YouTubeEmbedPlayerProps) {
  const [playing, setPlaying] = useState(false);
  const poster = thumbnail || `https://i.ytimg.com/vi/${videoId}/hqdefault.jpg`;

  if (playing) {
    return (
      <div className="relative aspect-video w-full overflow-hidden bg-black">
        <iframe
          src={`https://www.youtube-nocookie.com/embed/${videoId}?autoplay=1&rel=0&modestbranding=1&playsinline=1`}
          title={title}
          allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share"
          allowFullScreen
          className="h-full w-full border-0"
        />
      </div>
    );
  }

  return (
    <button
      type="button"
      onClick={() => setPlaying(true)}
      aria-label={`Play YouTube video: ${title}`}
      className="group relative aspect-video w-full overflow-hidden bg-slate-950 text-left focus:outline-none"
    >
      <img
        src={poster}
        alt={title}
        loading="lazy"
        className="h-full w-full object-cover transition duration-500 group-hover:scale-105 group-hover:opacity-90"
      />
      <div className="absolute inset-0 bg-gradient-to-t from-black/70 via-black/20 to-transparent" />

      {/* Center iPhone Liquid Glass Play Button */}
      <div className="absolute inset-0 flex items-center justify-center">
        <span className="flex h-16 w-16 items-center justify-center rounded-full border border-white/60 bg-white/25 text-white shadow-[0_14px_34px_rgba(239,68,68,0.55)] backdrop-blur-xl transition duration-300 group-hover:scale-110 group-hover:bg-[#EF4444] sm:h-20 sm:w-20">
          <Play className="ml-1 h-7 w-7 fill-current sm:h-9 sm:w-9" />
        </span>
      </div>

      {/* Bottom Floating Pill */}
      <div className="absolute bottom-3 left-3 flex items-center gap-2">
        <span className="inline-flex items-center gap-1.5 rounded-full border border-white/30 bg-black/55 px-3 py-1 text-[11px] font-bold text-white backdrop-blur-md">
          <span className="h-2 w-2 rounded-full bg-[#EF4444]" /> Watch Inline on TENUPS
        </span>
      </div>
    </button>
  );
}
