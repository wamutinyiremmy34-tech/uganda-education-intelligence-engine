import { Skeleton } from "@/components/ui/skeleton";

export default function TutorLoading() {
  return (
    <div className="flex h-[calc(100vh-3.5rem)] flex-col">
      {/* Top toolbar */}
      <div className="flex flex-col gap-3 border-b border-border p-4">
        <div className="flex items-center justify-between gap-2">
          <div className="flex items-center gap-3">
            <Skeleton className="size-9 rounded-xl" />
            <div className="flex flex-col gap-1">
              <Skeleton className="h-5 w-24" />
              <Skeleton className="h-3 w-40" />
            </div>
          </div>
          <Skeleton className="h-8 w-20" />
        </div>
        {/* Curriculum selector */}
        <div className="flex flex-wrap gap-2">
          {[1, 2, 3].map((i) => <Skeleton key={i} className="h-9 w-36 rounded-lg" />)}
        </div>
      </div>
      {/* Chat area empty state */}
      <div className="flex flex-1 items-center justify-center">
        <div className="flex flex-col items-center gap-2">
          <Skeleton className="h-5 w-40" />
          <Skeleton className="h-4 w-56" />
        </div>
      </div>
      {/* Input bar */}
      <div className="border-t border-border p-4">
        <Skeleton className="h-12 w-full rounded-xl" />
      </div>
    </div>
  );
}
