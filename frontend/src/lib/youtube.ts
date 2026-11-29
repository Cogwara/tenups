export function extractYouTubeVideoId(
  url?: string | null,
  stats?: Record<string, string | number> | null
): string | null {
  if (
    stats &&
    typeof stats.youtube_video_id === "string" &&
    stats.youtube_video_id.trim()
  ) {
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
