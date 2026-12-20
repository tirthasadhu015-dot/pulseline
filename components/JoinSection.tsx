"use client";

import React, { useState } from "react";
import { RoutingTier } from "@/lib/types";

interface JoinSectionProps {
    onRegisterProvider: (payload: {
        name: string;
        providerType: string;
        facilityType: string;
        tier: RoutingTier;
    }) => void;
    onLogin: (accountType: string, username: string) => void;
    onOpenUserModal: () => void;
}

export function JoinSection({
    onRegisterProvider,
    onLogin,
    onOpenUserModal,
}: JoinSectionProps) {
    // Provider form
    const [practiceName, setPracticeName] = useState("");
    const [providerType, setProviderType] = useState("");
    const [facilityType, setFacilityType] = useState("");
    const [routingTier, setRoutingTier] = useState<RoutingTier | "">("");
    const [provUsername, setProvUsername] = useState("");
    const [provPassword, setProvPassword] = useState("");

    // Login form
    const [accountType, setAccountType] = useState("User");
    const [loginUsername, setLoginUsername] = useState("");
    const [loginPassword, setLoginPassword] = useState("");

    const handleProviderSubmit = (e: React.FormEvent) => {
        e.preventDefault();
        if (!practiceName.trim() || !providerType || !facilityType || !routingTier) {
            return;
        }
        onRegisterProvider({
            name: practiceName.trim(),
            providerType,
            facilityType,
            tier: routingTier as RoutingTier,
        });
        setPracticeName("");
        setProviderType("");
        setFacilityType("");
        setRoutingTier("");
        setProvUsername("");
        setProvPassword("");
    };

    const handleLoginSubmit = (e: React.FormEvent) => {
        e.preventDefault();
        if (!loginUsername.trim()) return;
        onLogin(accountType, loginUsername.trim());
        setLoginPassword("");
    };

    return (
        <section className="bg-[#ECE9E2] py-14 md:py-20">
            <div className="max-w-5xl mx-auto px-4 sm:px-6 space-y-8">
                <div>
                    <p className="font-display text-[11px] font-bold tracking-[0.14em] uppercase text-[#E53B96]">
                        GET STARTED
                    </p>
                    <h2 className="font-display text-3xl sm:text-4xl font-bold text-[#111917] mt-2">
                        Join PulseLine
                    </h2>
                </div>

                <div className="grid lg:grid-cols-2 gap-6 items-start">
                    {/* Left: Register as a provider */}
                    <div
                        id="provider-register"
                        className="rounded-xl bg-white border border-[#DCDAD2] p-6 sm:p-7 shadow-sm space-y-5"
                    >
                        <h3 className="font-display text-xl font-bold text-[#111917]">
                            Register as a provider
                        </h3>

                        <form onSubmit={handleProviderSubmit} className="space-y-4">
                            <div>
                                <label className="block text-xs font-bold text-[#1D2725] mb-1.5">
                                    Facility or practice name
                                </label>
                                <input
                                    type="text"
                                    required
                                    value={practiceName}
                                    onChange={(e) => setPracticeName(e.target.value)}
                                    className="w-full h-10 rounded-md border border-[#C8CCC9] px-3 text-sm focus:outline-none focus:border-[#0B6660]"
                                />
                            </div>

                            <div>
                                <label className="block text-xs font-bold text-[#1D2725] mb-1.5">
                                    Provider type
                                </label>
                                <select
                                    required
                                    value={providerType}
                                    onChange={(e) => setProviderType(e.target.value)}
                                    className="w-full h-10 rounded-md border border-[#C8CCC9] bg-white px-3 text-sm focus:outline-none focus:border-[#0B6660]"
                                >
                                    <option value="">Select type</option>
                                    <option value="Doctor">Doctor</option>
                                    <option value="Clinic">Clinic</option>
                                    <option value="Hospital">Hospital</option>
                                    <option value="Nursing Home">Nursing Home</option>
                                </select>
                            </div>

                            <div>
                                <label className="block text-xs font-bold text-[#1D2725] mb-1.5">
                                    Facility type
                                </label>
                                <select
                                    required
                                    value={facilityType}
                                    onChange={(e) => setFacilityType(e.target.value)}
                                    className="w-full h-10 rounded-md border border-[#C8CCC9] bg-white px-3 text-sm focus:outline-none focus:border-[#0B6660]"
                                >
                                    <option value="">Select type</option>
                                    <option value="Private">Private</option>
                                    <option value="Government">Government</option>
                                    <option value="Community / NGO">Community / NGO</option>
                                </select>
                            </div>

                            <div>
                                <label className="block text-xs font-bold text-[#1D2725] mb-1.5">
                                    Routing tier
                                </label>
                                <select
                                    required
                                    value={routingTier}
                                    onChange={(e) =>
                                        setRoutingTier(e.target.value as RoutingTier | "")
                                    }
                                    className="w-full h-10 rounded-md border border-[#C8CCC9] bg-white px-3 text-sm focus:outline-none focus:border-[#0B6660]"
                                >
                                    <option value="">Select tier</option>
                                    <option value="Affordable">Affordable</option>
                                    <option value="Government">Government</option>
                                    <option value="Private">Private</option>
                                </select>
                            </div>

                            <div>
                                <label className="block text-xs font-bold text-[#1D2725] mb-1.5">
                                    Username
                                </label>
                                <input
                                    type="text"
                                    required
                                    value={provUsername}
                                    onChange={(e) => setProvUsername(e.target.value)}
                                    className="w-full h-10 rounded-md border border-[#C8CCC9] px-3 text-sm focus:outline-none focus:border-[#0B6660]"
                                />
                            </div>

                            <div>
                                <label className="block text-xs font-bold text-[#1D2725] mb-1.5">
                                    Password
                                </label>
                                <input
                                    type="password"
                                    required
                                    value={provPassword}
                                    onChange={(e) => setProvPassword(e.target.value)}
                                    className="w-full h-10 rounded-md border border-[#C8CCC9] px-3 text-sm focus:outline-none focus:border-[#0B6660]"
                                />
                            </div>

                            <button
                                type="submit"
                                className="w-full h-10 rounded-md border border-[#0B6660] text-[#0B6660] text-sm font-semibold hover:bg-[#0B6660] hover:text-white transition-colors cursor-pointer"
                            >
                                Submit for verification
                            </button>

                            <a
                                href="#login-card"
                                className="inline-block text-xs font-medium text-[#0B6660] underline"
                            >
                                Log in
                            </a>
                        </form>
                    </div>

                    {/* Right column: Log in + Dark teal patient card */}
                    <div className="space-y-6">
                        <div
                            id="login-card"
                            className="rounded-xl bg-white border border-[#DCDAD2] p-6 sm:p-7 shadow-sm space-y-5"
                        >
                            <h3 className="font-display text-xl font-bold text-[#111917]">
                                Log in
                            </h3>

                            <form onSubmit={handleLoginSubmit} className="space-y-4">
                                <div>
                                    <label className="block text-xs font-bold text-[#1D2725] mb-1.5">
                                        Account type
                                    </label>
                                    <select
                                        value={accountType}
                                        onChange={(e) => setAccountType(e.target.value)}
                                        className="w-full h-10 rounded-md border border-[#C8CCC9] bg-white px-3 text-sm focus:outline-none focus:border-[#0B6660]"
                                    >
                                        <option value="User">User</option>
                                        <option value="Provider">Provider</option>
                                        <option value="Admin">Admin</option>
                                    </select>
                                </div>

                                <div>
                                    <label className="block text-xs font-bold text-[#1D2725] mb-1.5">
                                        Username
                                    </label>
                                    <input
                                        type="text"
                                        required
                                        value={loginUsername}
                                        onChange={(e) => setLoginUsername(e.target.value)}
                                        className="w-full h-10 rounded-md border border-[#C8CCC9] px-3 text-sm focus:outline-none focus:border-[#0B6660]"
                                    />
                                </div>

                                <div>
                                    <label className="block text-xs font-bold text-[#1D2725] mb-1.5">
                                        Password
                                    </label>
                                    <input
                                        type="password"
                                        required
                                        value={loginPassword}
                                        onChange={(e) => setLoginPassword(e.target.value)}
                                        className="w-full h-10 rounded-md border border-[#C8CCC9] px-3 text-sm focus:outline-none focus:border-[#0B6660]"
                                    />
                                </div>

                                <button
                                    type="submit"
                                    className="w-full h-10 rounded-md border border-[#0B6660] text-[#0B6660] text-sm font-semibold hover:bg-[#0B6660] hover:text-white transition-colors cursor-pointer"
                                >
                                    Log in
                                </button>
                            </form>
                        </div>

                        {/* Dark Teal Patient Free Card */}
                        <div className="rounded-xl bg-[#0B6660] text-white p-6 sm:p-7 space-y-4">
                            <h3 className="font-display text-xl font-bold leading-snug">
                                Patients always use PulseLine free.
                            </h3>
                            <p className="text-xs sm:text-sm text-white/90 leading-relaxed">
                                Hospitals, doctors and nursing homes join after admin
                                verification. Referral terms for private facilities are shared
                                during registration.
                            </p>
                            <div className="flex flex-wrap items-center gap-5 pt-2 text-xs font-semibold">
                                <button
                                    type="button"
                                    onClick={onOpenUserModal}
                                    className="underline underline-offset-4 hover:text-white/80 cursor-pointer"
                                >
                                    Create user account
                                </button>
                                <a
                                    href="#provider-register"
                                    className="underline underline-offset-4 hover:text-white/80"
                                >
                                    Register as provider
                                </a>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        </section>
    );
}