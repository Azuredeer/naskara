import Link from "next/link";

export default function Home() {
  return (
    <main className="mx-auto flex w-full max-w-3xl flex-1 flex-col justify-center px-6 py-16">
      <p className="text-sm font-medium tracking-wide text-accent">Universitas Syiah Kuala</p>
      <h1 className="mt-2 text-4xl font-semibold leading-tight">USK Academic Writer</h1>
      <p className="mt-4 max-w-xl text-lg text-muted">
        Tulis tugas akhir dengan editor visual. Format halaman, penomoran, daftar isi, dan daftar pustaka
        mengikuti pedoman prodi secara otomatis.
      </p>
      <div className="mt-8 flex gap-3">
        <Link href="/login" className="rounded-md bg-accent px-5 py-2.5 font-medium text-white hover:opacity-90">
          Masuk
        </Link>
        <Link href="/register" className="rounded-md border border-border bg-surface px-5 py-2.5 font-medium hover:bg-background">
          Daftar
        </Link>
      </div>
    </main>
  );
}
