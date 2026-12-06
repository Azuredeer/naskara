// Kerangka formulir saat halaman masuk/daftar sedang dimuat (menghindari halaman tampak kosong).
export function AuthSkeleton({ fields = 2 }: { fields?: number }) {
  return (
    <div aria-hidden className="animate-pulse space-y-4">
      {Array.from({ length: fields }, (_, i) => (
        <div key={i} className="space-y-1.5">
          <div className="h-3.5 w-20 rounded bg-subtle" />
          <div className="h-11 rounded-md border border-border bg-surface" />
        </div>
      ))}
      <div className="h-11 rounded-md bg-accent/80" />
    </div>
  );
}
