"use client";

import React from "react";
import Image from "next/image";
import { motion } from "framer-motion";
import { TRANSLATIONS } from "@/lib/data";
import { LangCode } from "@/lib/types";
import { AmbientOrbs } from "./MotionPrimitives";

interface HeroProps {
    language: LangCode;
    onSelectLanguage: (lang: LangCode) => void;
}

export function Hero({ language, onSelectLanguage }: HeroProps) {
    const t = TRANSLATIONS[language];

    return (
        <section
            id="top"
            className="relative overflow-hidden bg-[#FAF8F1] pt-10 pb-14 md:pt-14 md:pb-20"
        >
            <AmbientOrbs variant="warm" />

            <div className="relative z-10 max-w-6xl mx-auto px-4 sm:px-6 grid lg:grid-cols-12 gap-10 items-center">
                <motion.div
                    initial={{ opacity: 0, y: 20 }}
                    whileInView={{ opacity: 1, y: 0 }}
                    viewport={{ once: false, amount: 0.15 }}
                    transition={{ duration: 0.6, ease: [0.22, 1, 0.36, 1] }}
                    className="lg:col-span-6 space-y-6"
                >
                    <p className="font-display text-[11px] font-bold tracking-[0.14em] uppercase text-[#E53B96]">
                        {t.eyebrow}
                    </p>

                    <h1 className="font-display text-4xl sm:text-5xl lg:text-[54px] font-bold leading-[1.06] tracking-tight text-[#111917]">
                        {t.heroLine1}
                        <br />
                        {t.heroLine2}
                    </h1>

                    <p className="text-sm sm:text-base text-[#4B5855] max-w-md leading-relaxed">
                        {t.heroSub}
                    </p>

                    <div className="flex flex-wrap items-center gap-3 pt-1">
                        <a
                            href="#send-request"
                            className="px-5 py-3 rounded-md bg-[#0B6660] text-white text-xs sm:text-sm font-semibold hover:bg-[#09534E] hover:-translate-y-0.5 transition-all"
                        >
                            {t.ctaRequest}
                        </a>
                        <a
                            href="#compare-services"
                            className="px-5 py-3 rounded-md border border-[#0B6660] text-[#0B6660] bg-[#FAF8F1]/70 text-xs sm:text-sm font-semibold hover:bg-[#0B6660]/5 hover:-translate-y-0.5 transition-all"
                        >
                            {t.ctaCompare}
                        </a>
                    </div>

                    <div className="pt-4 border-t border-[#E3DFD4] max-w-md">
                        <p className="font-display text-[10px] font-semibold tracking-[0.12em] uppercase text-[#6D7875] mb-2.5">
                            SUPPORTED LANGUAGES
                        </p>
                        <div className="flex flex-wrap items-center gap-5 text-xs sm:text-sm font-semibold text-[#111917]">
                            <button
                                type="button"
                                onClick={() => onSelectLanguage("BN")}
                                className={`cursor-pointer hover:text-[#0B6660] transition-colors ${language === "BN"
                                        ? "text-[#0B6660] underline underline-offset-4"
                                        : ""
                                    }`}
                            >
                                বাংলা Bengali
                            </button>
                            <button
                                type="button"
                                onClick={() => onSelectLanguage("HI")}
                                className={`cursor-pointer hover:text-[#0B6660] transition-colors ${language === "HI"
                                        ? "text-[#0B6660] underline underline-offset-4"
                                        : ""
                                    }`}
                            >
                                हिन्दी Hindi
                            </button>
                            <button
                                type="button"
                                onClick={() => onSelectLanguage("EN")}
                                className={`cursor-pointer hover:text-[#0B6660] transition-colors ${language === "EN"
                                        ? "text-[#0B6660] underline underline-offset-4"
                                        : ""
                                    }`}
                            >
                                English
                            </button>
                        </div>
                    </div>
                </motion.div>

                <motion.div
                    initial={{ opacity: 0, scale: 0.96 }}
                    whileInView={{ opacity: 1, scale: 1 }}
                    viewport={{ once: false, amount: 0.15 }}
                    transition={{ duration: 0.65, delay: 0.1, ease: [0.22, 1, 0.36, 1] }}
                    className="lg:col-span-6"
                >
                    <div className="animate-gentle-float">
                        <Image
                            src="/hero-illustration.png"
                            alt="Woman using smartphone for care routing near a community clinic"
                            width={520}
                            height={520}
                            priority
                            className="w-full h-auto max-w-[500px] mx-auto select-none mix-blend-multiply"
                        />
                    </div>
                </motion.div>
            </div>
        </section>
    );
}