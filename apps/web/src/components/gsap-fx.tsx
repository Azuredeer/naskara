"use client";

// Animasi GSAP bergaya komik/neobrutalism. Semua efek dinonaktifkan bila pengguna memilih "kurangi gerakan"
// (gsap.matchMedia), sehingga konten tetap tampil apa adanya.
import { useGSAP } from "@gsap/react";
import gsap from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";
import { Fragment, useRef, type ReactNode } from "react";

gsap.registerPlugin(useGSAP, ScrollTrigger);

const MOTION_OK = "(prefers-reduced-motion: no-preference)";

/** Judul yang muncul kata demi kata dengan pantulan (elastic), seperti panel komik. */
export function BounceHeadline({ text, highlight, className = "" }: { text: string; highlight?: string; className?: string }) {
  const ref = useRef<HTMLHeadingElement>(null);
  useGSAP(() => {
    const mm = gsap.matchMedia();
    mm.add(MOTION_OK, () => {
      gsap.from(".word", { yPercent: 110, rotate: () => gsap.utils.random(-12, 12), opacity: 0, duration: 0.9, ease: "elastic.out(1, 0.55)", stagger: 0.07 });
    });
    return () => mm.revert();
  }, { scope: ref });
  const words = text.split(" ");
  return (
    <h1 ref={ref} className={className} aria-label={text}>
      {words.map((w, i) => (
        <Fragment key={i}>
          <span aria-hidden className="inline-block overflow-hidden pb-2 pr-1 align-bottom">
            <span className={`word inline-block ${highlight && w.replace(/[.,]/g, "") === highlight ? "rounded-lg border-2 border-ink bg-pop-yellow px-2 shadow-[4px_4px_0_#121212]" : ""}`}>{w}</span>
          </span>
          {/* spasi di luar kotak inline-block agar tidak hilang */}
          {i < words.length - 1 && " "}
        </Fragment>
      ))}
    </h1>
  );
}

/** Pita berjalan (marquee) tanpa henti, mis. daftar prodi. */
export function Marquee({ items, className = "" }: { items: string[]; className?: string }) {
  const ref = useRef<HTMLDivElement>(null);
  useGSAP(() => {
    const mm = gsap.matchMedia();
    mm.add(MOTION_OK, () => {
      gsap.to(".marquee-track", { xPercent: -50, duration: 28, ease: "none", repeat: -1 });
    });
    return () => mm.revert();
  }, { scope: ref });
  const row = items.flatMap((t, i) => [<span key={`t${i}`}>{t}</span>, <span key={`s${i}`} aria-hidden className="text-pop-yellow">★</span>]);
  return (
    <div ref={ref} className={`overflow-hidden border-y-2 border-ink bg-ink py-3 text-white ${className}`} aria-label={items.join(", ")}>
      <div aria-hidden className="marquee-track flex w-max gap-6 whitespace-nowrap font-display text-xl uppercase tracking-wide">
        {row}
        {row}
      </div>
    </div>
  );
}

/** Anak-anak dengan kelas `.reveal` muncul (naik + sedikit berputar) saat digulir ke layar. */
export function ScrollReveal({ children, className = "" }: { children: ReactNode; className?: string }) {
  const ref = useRef<HTMLDivElement>(null);
  useGSAP(() => {
    const mm = gsap.matchMedia();
    mm.add(MOTION_OK, () => {
      ScrollTrigger.batch(gsap.utils.toArray<HTMLElement>(".reveal", ref.current), {
        start: "top 88%",
        once: true,
        onEnter: (els) => gsap.from(els, { y: 40, rotate: () => gsap.utils.random(-3, 3), opacity: 0, duration: 0.7, ease: "back.out(1.7)", stagger: 0.1 }),
      });
    });
    return () => mm.revert();
  }, { scope: ref });
  return <div ref={ref} className={className}>{children}</div>;
}

/** Kotak-kotak `.pop-in` masuk dengan efek elastis berurutan (dashboard). */
export function PopIn({ children, className = "" }: { children: ReactNode; className?: string }) {
  const ref = useRef<HTMLDivElement>(null);
  useGSAP(() => {
    const mm = gsap.matchMedia();
    mm.add(MOTION_OK, () => {
      gsap.from(".pop-in", { scale: 0.85, y: 24, rotate: () => gsap.utils.random(-4, 4), opacity: 0, duration: 0.8, ease: "elastic.out(1, 0.6)", stagger: 0.08 });
    });
    return () => mm.revert();
  }, { scope: ref });
  return <div ref={ref} className={className}>{children}</div>;
}

/** Bintang komik yang berputar pelan (dekorasi). */
export function SpinStar({ className = "", label = "" }: { className?: string; label?: string }) {
  const ref = useRef<HTMLDivElement>(null);
  useGSAP(() => {
    const mm = gsap.matchMedia();
    mm.add(MOTION_OK, () => {
      gsap.to(ref.current, { rotate: 360, duration: 14, ease: "none", repeat: -1 });
    });
    return () => mm.revert();
  }, { scope: ref });
  return (
    <div ref={ref} aria-hidden className={`grid place-items-center ${className}`}>
      <svg viewBox="0 0 100 100" className="size-full drop-shadow-[3px_3px_0_#121212]">
        <polygon points="50,2 61,35 96,35 68,57 79,92 50,71 21,92 32,57 4,35 39,35" fill="var(--pop-yellow)" stroke="#121212" strokeWidth="4" strokeLinejoin="round" />
      </svg>
      {label && <span className="absolute font-display text-[11px] uppercase text-ink">{label}</span>}
    </div>
  );
}
