import React from "react";
import { BottomCtaIllustration } from "./Illustrations";

interface FooterCtaProps {
    onOpenUserModal: () => void;
}

export function FooterCta({ onOpenUserModal }: FooterCtaProps) {
    return (
        <footer className="bg-[#FAF8F1]">
            {/* Bottom CTA Band */}
            <div className="max-w-5xl mx-auto px-4 sm:px-6 py-14 md:py-20 grid md:grid-cols-12 gap-8 items-center">
                <div className="md:col-span-5">
                    <BottomCtaIllustration />
                </div>
                <div className="md:col-span-7 space-y-4">
                    <h2 className="font-display text-2xl sm:text-3xl font-bold leading-tight text-[#111917]">
                        Making first-step healthcare discovery accessible for everyone
                    </h2>
                    <p className="text-xs sm:text-sm text-[#5A6663] leading-relaxed max-w-lg">
                        PulseLine is a routing and coordination prototype. It is not a
                        diagnostic tool, emergency dispatch or a substitute for professional
                        medical advice.
                    </p>
                    <div className="pt-2">
                        <a
                            href="tel:8158077015"
                            className="inline-block px-6 py-3 rounded-md bg-[#E53B96] text-white text-xs sm:text-sm font-semibold hover:bg-[#CC2B82] transition-colors"
                        >
                            In an emergency, call 8158077015
                        </a>
                    </div>
                </div>
            </div>

            {/* Bottom Footer Bar */}
            <div className="border-t border-[#E5E2D9]">
                <div className="max-w-6xl mx-auto px-4 sm:px-6 py-5 flex flex-col sm:flex-row items-center justify-between gap-4 text-xs text-[#5A6663]">
                    <a
                        href="#top"
                        className="flex items-center gap-1.5 font-display font-bold text-[#0B6660] text-sm"
                    >
                        <span className="text-[#E53B96]">♥</span> PulseLine
                    </a>

                    <nav className="flex flex-wrap items-center justify-center gap-5">
                        <a href="#top" className="hover:text-[#0B6660]">Home</a>
                        <a href="#login-card" className="hover:text-[#0B6660]">User Login</a>
                        <button
                            type="button"
                            onClick={onOpenUserModal}
                            className="hover:text-[#0B6660] cursor-pointer"
                        >
                            User Register
                        </button>
                        <a href="#provider-register" className="hover:text-[#0B6660]">
                            Provider Register
                        </a>
                        <a href="#portals" className="hover:text-[#0B6660]">
                            Provider Portal
                        </a>
                        <a href="#admin-portal" className="hover:text-[#0B6660]">
                            Admin Portal
                        </a>
                    </nav>
                </div>
            </div>
        </footer>
    );
}