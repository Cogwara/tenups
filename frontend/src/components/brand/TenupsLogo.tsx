import React from "react";

interface TenupsLogoProps {
  variant?: "dark" | "light" | "auto";
  size?: "sm" | "md" | "lg";
  showTagline?: boolean;
}

export function TenupsLogo({
  variant = "auto",
  size = "md",
  showTagline = false,
}: TenupsLogoProps) {
  const iconDims = size === "sm" ? 28 : size === "lg" ? 42 : 34;
  const textSize =
    size === "sm" ? "text-lg" : size === "lg" ? "text-3xl" : "text-2xl";

  const wordColor =
    variant === "light"
      ? "text-white"
      : variant === "dark"
      ? "text-[#0F172A]"
      : "text-[#0F172A] dark:text-white";

  return (
    <div className="inline-flex items-center gap-2.5 select-none">
      <svg
        width={iconDims}
        height={iconDims}
        viewBox="0 0 128 128"
        fill="none"
        aria-hidden="true"
        className="shrink-0 rounded-lg shadow-sm"
      >
        <rect
          width="128"
          height="128"
          rx="26"
          fill={variant === "light" ? "#1E293B" : "#0F172A"}
        />
        <path d="M26 36H80V52H61V96H45V52H26V36Z" fill="#FFFFFF" />
        <path d="M84 36L104 60H91V96H77V60H64L84 36Z" fill="#F97316" />
      </svg>
      <div className="flex flex-col leading-none">
        <span
          className={`font-display font-black tracking-tight ${textSize} ${wordColor}`}
        >
          TEN<span className="text-[#F97316]">UPS</span>
        </span>
        {showTagline && (
          <span className="mt-0.5 text-[10px] font-semibold uppercase tracking-[0.2em] text-slate-500 dark:text-slate-400">
            The World, Ranked.
          </span>
        )}
      </div>
    </div>
  );
}
