import React, { useRef } from "react";
import { motion, useReducedMotion } from "framer-motion";

// Apparition progressive au scroll, respectant prefers-reduced-motion.
export const Reveal = ({ children, delay = 0, duration = 0.5, y = 18, className = "", skipAnimation = false, onReveal }) => {
  const reduce = useReducedMotion();
  const hasReportedReveal = useRef(false);
  const handleAnimationComplete = () => {
    if (hasReportedReveal.current) return;
    hasReportedReveal.current = true;
    onReveal?.();
  };

  if (reduce || skipAnimation) return <div className={className}>{children}</div>;
  return (
    <motion.div
      className={className}
      initial={{ opacity: 0, y }}
      whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true, margin: "-60px" }}
      transition={{ duration, delay, ease: [0.22, 1, 0.36, 1] }}
      onAnimationComplete={handleAnimationComplete}
    >
      {children}
    </motion.div>
  );
};

export default Reveal;
