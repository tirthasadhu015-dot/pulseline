"use client";

import React, { useState } from "react";
import {
    AnimatePresence,
    motion,
    useMotionValueEvent,
    useScroll,
    useSpring,
} from "framer-motion";

/** Thin scroll-progress indicator pinned to the top of the viewport */
export function ScrollProgressBar() {
    const { scrollYProgress } = useScroll();
    const scaleX = useSpring(scrollYProgress, {
        stiffness: 160,
        damping: 26,
        restDelta: 0.001,
    });

    return (
        <motion.div
            style={{ scaleX }}
            className="fixed top-0 left-0 right-0 h-[3px] bg-gradient-to-r from-[#0B6660] via-[#138C84] to-[#E53B96] origin-left z-50 pointer-events-none"
        />
    );
}

/** Bidirectional scroll reveal — animates on both scroll down AND scroll up */
export function ScrollReveal({
    children,
    delay = 0,
    y = 22,
    className = "",
}: {
    children: React.ReactNode;
    delay?: number;
    y?: number;
    className?: string;
}) {
    return (
        <motion.div
            initial={{ opacity: 0, y }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: false, amount: 0.06 }}
            transition={{
                duration: 0.55,
                delay,
                ease: [0.22, 1, 0.36, 1],
            }}
            className={className}
        >
            {children}
        </motion.div>
    );
}

/** Floating button that smoothly scrolls back to the top */
export function BackToTopButton() {
    const { scrollY } = useScroll();
    const [visible, setVisible] = useState(false);

    useMotionValueEvent(scrollY, "change", (latest) => {
        setVisible(latest > 420);
    });

    return (
        <AnimatePresence>
            {visible && (
                <motion.button
                    type="button"
                    aria-label="Scroll back to top"
                    initial={{ opacity: 0, y: 16, scale: 0.9 }}
                    animate={{ opacity: 1, y: 0, scale: 1 }}
                    exit={{ opacity: 0, y: 16, scale: 0.9 }}
                    transition={{ duration: 0.25 }}
                    onClick={() => window.scrollTo({ top: 0, behavior: "smooth" })}
                    className="fixed bottom-5 left-5 z-40 h-10 px-3.5 rounded-full bg-[#0B6660] text-white text-xs font-semibold shadow-md hover:bg-[#09534E] hover:-translate-y-0.5 transition-all cursor-pointer flex items-center gap-1.5"
                >
                    <span>↑</span>
                    <span>Top</span>
                </motion.button>
            )}
        </AnimatePresence>
    );
}

/** Soft, slow-drifting background color orbs tuned to the PulseLine palette */
export function AmbientOrbs({
    variant = "warm",
}: {
    variant?: "warm" | "mint";
}) {
    const topLeftColor =
        variant === "warm" ? "bg-[#0B6660]/[0.07]" : "bg-[#0B6660]/[0.10]";
    const bottomRightColor =
        variant === "warm" ? "bg-[#E53B96]/[0.06]" : "bg-[#138C84]/[0.08]";

    return (
        <div
            aria-hidden="true"
            className="pointer-events-none absolute inset-0 overflow-hidden"
        >
            <div
                className={`absolute -top-24 -left-20 h-80 w-80 rounded-full blur-3xl animate-ambient-slow ${topLeftColor}`}
            />
            <div
                className={`absolute -bottom-24 -right-16 h-96 w-96 rounded-full blur-3xl animate-ambient-reverse ${bottomRightColor}`}
            />
            <div
                className="absolute inset-0 opacity-[0.22]"
                style={{
                    backgroundImage:
                        "radial-gradient(#0B6660 0.75px, transparent 0.75px)",
                    backgroundSize: "28px 28px",
                }}
            />
        </div>
    );
}