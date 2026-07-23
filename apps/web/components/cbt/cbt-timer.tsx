"use client";

import * as React from "react";
import { TimerIcon } from "lucide-react";

import { cn } from "@/lib/utils";

const LOW_TIME_THRESHOLD_SECONDS = 60;

export function CBTTimer({ totalSeconds, onExpire }: { totalSeconds: number; onExpire: () => void }) {
  const [remaining, setRemaining] = React.useState(totalSeconds);
  const onExpireRef = React.useRef(onExpire);
  onExpireRef.current = onExpire;

  React.useEffect(() => {
    if (remaining <= 0) {
      onExpireRef.current();
      return;
    }
    const interval = setInterval(() => setRemaining((value) => Math.max(0, value - 1)), 1000);
    return () => clearInterval(interval);
  }, [remaining > 0]); // eslint-disable-line react-hooks/exhaustive-deps

  const minutes = Math.floor(remaining / 60);
  const seconds = remaining % 60;
  const lowTime = remaining <= LOW_TIME_THRESHOLD_SECONDS;

  return (
    <div
      className={cn(
        "flex items-center gap-1.5 rounded-full border px-3.5 py-1.5 text-sm font-semibold tabular-nums transition-colors",
        lowTime
          ? "animate-pulse border-destructive/40 bg-destructive/10 text-destructive"
          : "border-primary/20 bg-primary/5 text-foreground",
      )}
      role="timer"
      aria-label="Time remaining"
    >
      <TimerIcon className={cn("size-4", !lowTime && "text-primary")} />
      {minutes}:{seconds.toString().padStart(2, "0")}
    </div>
  );
}
