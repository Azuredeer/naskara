// Sengaja tanpa animasi transisi halaman: konten tampil seketika saat navigasi (lebih cepat terasa).
export default function Template({ children }: { children: React.ReactNode }) {
  return <div className="flex flex-1 flex-col">{children}</div>;
}
