"use client";

import React, { useState } from "react";
import { LangCode } from "@/lib/types";

interface NavbarProps {
    language: LangCode;
    onApplyLanguage: (lang: LangCode) => void;
    onOpenUserModal: () => void;
}

export function Navbar({
    language,
    onApplyLanguage,
    onOpenUserModal,
}: NavbarProps) {
    const [selectedLang, setSelectedLang] = useState<LangCode>(language);
    const [mobileOpen, setMobileOpen] = useState(false);

    return (
        <header className="sticky top-0 z-40 bg-[#FAF8F1]/95 backdrop-blur border-b border-[#E5E2D9]">
            <div className="max-w-6xl mx-auto px-4 sm:px-6 h-16 flex items-center justify-between gap-4">
                <a
                    href="#top"
                    className="font-display font-bold tracking-tight text-[#0B6660] text-sm sm:text-base"
                >
                    PULSE LINE
                </a>

                {/* Desktop controls + navigation */}
                <div className="hidden lg:flex items-center gap-5 text-xs font-medium text-[#1D2725]">
                    <div className="flex items-center gap-2">
                        <select
                            aria-label="Select language"
                            value={selectedLang}
                            onChange={(e) => setSelectedLang(e.target.value as LangCode)}
                            className="h-9 rounded-md border border-[#CFCBC0] bg-white px-3 text-xs font-medium text-[#1D2725] focus:outline-none focus:border-[#0B6660]"
                        >
                            <option value="EN">English (EN)</option>
                            <option value="BN">বাংলা (BN)</option>
                            <option value="HI">हिन्दी (HI)</option>
                        </select>
                        <button
                            type="button"
                            onClick={() => onApplyLanguage(selectedLang)}
                            className="h-9 px-3.5 rounded-md border border-[#0B6660] text-[#0B6660] font-semibold hover:bg-[#0B6660] hover:text-white transition-colors"
                        >
                            Apply
                        </button>
                    </div>

                    <nav className="flex items-center gap-5">
                        <a href="#top" className="hover:text-[#0B6660] transition-colors">
                            Home
                        </a>
                        <a href="#login-card" className="hover:text-[#0B6660] transition-colors">
                            User Login
                        </a>
                        <button
                            type="button"
                            onClick={onOpenUserModal}
                            className="hover:text-[#0B6660] transition-colors cursor-pointer"
                        >
                            User Register
                        </button>
                        <a href="#provider-register" className="hover:text-[#0B6660] transition-colors">
                            Provider Register
                        </a>
                        <a href="#portals" className="hover:text-[#0B6660] transition-colors">
                            Provider Portal
                        </a>
                        <a href="#admin-portal" className="hover:text-[#0B6660] transition-colors">
                            Admin Portal
                        </a>
                    </nav>
                </div>

                {/* Mobile menu button */}
                <button
                    type="button"
                    onClick={() => setMobileOpen(!mobileOpen)}
                    className="lg:hidden px-3 py-1.5 rounded border border-[#CFCBC0] text-xs font-semibold text-[#0B6660]"
                >
                    {mobileOpen ? "Close" : "Menu"}
                </button>
            </div>

            {/* Mobile Dropdown */}
            {mobileOpen && (
                <div className="lg:hidden border-t border-[#E5E2D9] bg-[#FAF8F1] px-4 py-4 space-y-3 text-sm">
                    <div className="flex items-center gap-2">
                        <select
                            value={selectedLang}
                            onChange={(e) => setSelectedLang(e.target.value as LangCode)}
                            className="flex-1 h-9 rounded-md border border-[#CFCBC0] bg-white px-3 text-xs"
                        >
                            <option value="EN">English (EN)</option>
                            <option value="BN">বাংলা (BN)</option>
                            <option value="HI">हिन्दी (HI)</option>
                        </select>
                        <button
                            type="button"
                            onClick={() => {
                                onApplyLanguage(selectedLang);
                                setMobileOpen(false);
                            }}
                            className="h-9 px-4 rounded-md border border-[#0B6660] text-[#0B6660] text-xs font-semibold"
                        >
                            Apply
                        </button>
                    </div>
                    <div className="grid grid-cols-2 gap-2 pt-2 text-xs font-medium">
                        <a href="#top" onClick={() => setMobileOpen(false)} className="py-1.5">Home</a>
                        <a href="#login-card" onClick={() => setMobileOpen(false)} className="py-1.5">User Login</a>
                        <button
                            type="button"
                            onClick={() => {
                                setMobileOpen(false);
                                onOpenUserModal();
                            }}
                            className="py-1.5 text-left"
                        >
                            User Register
                        </button>
                        <a href="#provider-register" onClick={() => setMobileOpen(false)} className="py-1.5">Provider Register</a>
                        <a href="#portals" onClick={() => setMobileOpen(false)} className="py-1.5">Provider Portal</a>
                        <a href="#admin-portal" onClick={() => setMobileOpen(false)} className="py-1.5">Admin Portal</a>
                    </div>
                </div>
            )}
        </header>
    );
}