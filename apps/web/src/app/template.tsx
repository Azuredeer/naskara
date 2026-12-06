"use client";

// Transisi halus antarhalaman: setiap navigasi me-mount ulang template ini (fade + naik sedikit).
// Mengikuti pengaturan "kurangi gerakan" lewat MotionConfig di layout.
import { motion } from "motion/react";

export default function Template({ children }: { children: React.ReactNode }) {
  return (
    <motion.div
      className="flex flex-1 flex-col"
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ type: "spring", stiffness: 260, damping: 30 }}
    >
      {children}
    </motion.div>
  );
}
