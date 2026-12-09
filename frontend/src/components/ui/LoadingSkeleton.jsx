import React from "react";

export function CardSkeleton({ count = 4 }) {
  return (
    <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6">
      {Array.from({ length: count }).map((_, idx) => (
        <div key={idx} className="enterprise-card animate-pulse p-5">
          <div className="h-3.5 w-24 rounded bg-slate-200" />
          <div className="mt-3 h-7 w-16 rounded bg-slate-200" />
          <div className="mt-2 h-3 w-20 rounded bg-slate-100" />
        </div>
      ))}
    </div>
  );
}

export function TableSkeleton({ rows = 5 }) {
  return (
    <div className="enterprise-card animate-pulse p-6">
      <div className="mb-4 h-5 w-40 rounded bg-slate-200" />
      <div className="space-y-3">
        {Array.from({ length: rows }).map((_, i) => (
          <div key={i} className="h-10 w-full rounded-lg bg-slate-100" />
        ))}
      </div>
    </div>
  );
}
