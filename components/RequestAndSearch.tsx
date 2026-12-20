"use client";

import React, { useEffect, useMemo, useState } from "react";
import { NEARBY_SERVICES, TRANSLATIONS } from "@/lib/data";
import { LangCode, NearbyService, RoutingTier } from "@/lib/types";

interface RequestAndSearchProps {
    language: LangCode;
    onCreateRequest: (payload: {
        patientName: string;
        phone: string;
        symptoms: string;
        facilityPreference: string;
        language: LangCode;
    }) => void;
}

const TIER_ORDER: Record<RoutingTier, number> = {
    Affordable: 1,
    Government: 2,
    Private: 3,
};

export function RequestAndSearch({
    language,
    onCreateRequest,
}: RequestAndSearchProps) {
    const t = TRANSLATIONS[language];

    // Send Health Request form state
    const [patientName, setPatientName] = useState("");
    const [phone, setPhone] = useState("+91 ");
    const [symptoms, setSymptoms] = useState("");
    const [facilityPreference, setFacilityPreference] = useState("No preference");
    const [reqLanguage, setReqLanguage] = useState<LangCode>(language);
    const [countdown, setCountdown] = useState(600);
    const [timerActive, setTimerActive] = useState(false);

    // Compare Nearby Services state
    const [locationQuery, setLocationQuery] = useState("");
    const [careQuery, setCareQuery] = useState("");
    const [searchFacilityType, setSearchFacilityType] = useState("No preference");
    const [hasSearched, setHasSearched] = useState(false);

    useEffect(() => {
        setReqLanguage(language);
    }, [language]);

    useEffect(() => {
        if (!timerActive || countdown <= 0) return;
        const id = setInterval(() => {
            setCountdown((prev) => (prev > 0 ? prev - 1 : 0));
        }, 1000);
        return () => clearInterval(id);
    }, [timerActive, countdown]);

    const formattedTimer = `${String(Math.floor(countdown / 60)).padStart(2, "0")}:${String(
        countdown % 60
    ).padStart(2, "0")}`;

    const handleRequestSubmit = (e: React.FormEvent) => {
        e.preventDefault();
        if (!patientName.trim() || !symptoms.trim()) return;
        onCreateRequest({
            patientName: patientName.trim(),
            phone: phone.trim(),
            symptoms: symptoms.trim(),
            facilityPreference,
            language: reqLanguage,
        });
        setCountdown(600);
        setTimerActive(true);
        setPatientName("");
        setPhone("+91 ");
        setSymptoms("");
    };

    const rankedServices = useMemo(() => {
        const loc = locationQuery.trim().toLowerCase();
        const care = careQuery.trim().toLowerCase();

        return [...NEARBY_SERVICES]
            .filter((svc) => {
                if (
                    searchFacilityType !== "No preference" &&
                    svc.facilityType !== searchFacilityType
                ) {
                    return false;
                }
                if (
                    loc &&
                    !svc.area.toLowerCase().includes(loc) &&
                    !svc.name.toLowerCase().includes(loc)
                ) {
                    return false;
                }
                if (
                    care &&
                    !svc.specialties.some((s) => s.includes(care)) &&
                    !svc.name.toLowerCase().includes(care)
                ) {
                    return false;
                }
                return true;
            })
            .sort((a, b) => {
                const tierDiff = TIER_ORDER[a.tier] - TIER_ORDER[b.tier];
                return tierDiff !== 0 ? tierDiff : a.distanceKm - b.distanceKm;
            });
    }, [locationQuery, careQuery, searchFacilityType]);

    const selectServiceForRequest = (svc: NearbyService) => {
        setFacilityPreference(svc.facilityType);
        if (!symptoms && careQuery) setSymptoms(careQuery);
        document.getElementById("send-request")?.scrollIntoView({ behavior: "smooth" });
    };

    return (
        <section className="bg-[#ECE9E2] py-10 md:py-14">
            <div className="max-w-5xl mx-auto px-4 sm:px-6 space-y-8">
                {/* Pilot Helpline Banner */}
                <div className="rounded-xl bg-[#D12828] text-white px-6 py-5 sm:px-8 flex flex-col sm:flex-row sm:items-center justify-between gap-4 shadow-sm">
                    <div>
                        <h2 className="font-display font-bold text-base sm:text-lg">
                            {t.helplineTitle}
                        </h2>
                        <p className="text-xs sm:text-sm text-white/90 mt-1 max-w-xl leading-relaxed">
                            {t.helplineSub}
                        </p>
                    </div>
                    <a
                        href="tel:8158077015"
                        className="font-display font-bold text-xl sm:text-2xl tracking-wide hover:underline shrink-0"
                    >
                        8158077015
                    </a>
                </div>

                {/* Send Health Request Card */}
                <div
                    id="send-request"
                    className="rounded-xl bg-white border-[1.5px] border-[#0B6660] p-6 sm:p-8 shadow-sm grid lg:grid-cols-12 gap-8"
                >
                    {/* Left column */}
                    <div className="lg:col-span-4 flex flex-col justify-between space-y-5">
                        <div className="space-y-3">
                            <p className="font-display text-[11px] font-bold tracking-[0.12em] uppercase text-[#0B6660]">
                                TIME REMAINING · {formattedTimer}
                            </p>
                            <h2 className="font-display text-2xl sm:text-[28px] font-bold leading-tight text-[#111917]">
                                {t.sendTitle}
                            </h2>
                            <p className="text-xs sm:text-sm text-[#5A6663] leading-relaxed">
                                Nearby facilities will review your request. Your phone number is
                                shared with the assigned facility.
                            </p>
                        </div>

                        <div className="rounded-lg bg-[#E4F4EE] p-4 text-xs text-[#0B6660] font-medium leading-relaxed">
                            Every request starts as Pending Verification. An ASHA worker or
                            clinic admin calls you to confirm before it goes live.
                        </div>
                    </div>

                    {/* Right column form */}
                    <form
                        onSubmit={handleRequestSubmit}
                        className="lg:col-span-8 space-y-4"
                    >
                        <div className="grid sm:grid-cols-2 gap-4">
                            <div>
                                <label className="block text-xs font-bold text-[#1D2725] mb-1.5">
                                    Patient name
                                </label>
                                <input
                                    type="text"
                                    required
                                    value={patientName}
                                    onChange={(e) => setPatientName(e.target.value)}
                                    className="w-full h-10 rounded-md border border-[#C8CCC9] px-3 text-sm focus:outline-none focus:border-[#0B6660]"
                                />
                            </div>
                            <div>
                                <label className="block text-xs font-bold text-[#1D2725] mb-1.5">
                                    Patient phone
                                </label>
                                <input
                                    type="tel"
                                    required
                                    value={phone}
                                    onChange={(e) => setPhone(e.target.value)}
                                    placeholder="+91"
                                    className="w-full h-10 rounded-md border border-[#C8CCC9] px-3 text-sm focus:outline-none focus:border-[#0B6660]"
                                />
                            </div>
                        </div>

                        <div>
                            <label className="block text-xs font-bold text-[#1D2725] mb-1.5">
                                Symptoms
                            </label>
                            <textarea
                                rows={3}
                                required
                                value={symptoms}
                                onChange={(e) => setSymptoms(e.target.value)}
                                placeholder="Describe what you are feeling"
                                className="w-full rounded-md border border-[#C8CCC9] p-3 text-sm focus:outline-none focus:border-[#0B6660]"
                            />
                        </div>

                        <div className="grid sm:grid-cols-2 gap-4">
                            <div>
                                <label className="block text-xs font-bold text-[#1D2725] mb-1.5">
                                    Preferred facility type (optional)
                                </label>
                                <select
                                    value={facilityPreference}
                                    onChange={(e) => setFacilityPreference(e.target.value)}
                                    className="w-full h-10 rounded-md border border-[#C8CCC9] bg-white px-3 text-sm focus:outline-none focus:border-[#0B6660]"
                                >
                                    <option value="No preference">No preference</option>
                                    <option value="Clinic">Clinic</option>
                                    <option value="Doctor">Doctor</option>
                                    <option value="Hospital">Hospital</option>
                                    <option value="Nursing Home">Nursing Home</option>
                                </select>
                            </div>
                            <div>
                                <label className="block text-xs font-bold text-[#1D2725] mb-1.5">
                                    Language
                                </label>
                                <select
                                    value={reqLanguage}
                                    onChange={(e) => setReqLanguage(e.target.value as LangCode)}
                                    className="w-full h-10 rounded-md border border-[#C8CCC9] bg-white px-3 text-sm focus:outline-none focus:border-[#0B6660]"
                                >
                                    <option value="EN">English (EN)</option>
                                    <option value="BN">বাংলা (BN)</option>
                                    <option value="HI">हिन्दी (HI)</option>
                                </select>
                            </div>
                        </div>

                        <button
                            type="submit"
                            className="w-full h-11 rounded-md bg-[#0B6660] text-white text-sm font-semibold hover:bg-[#09534E] transition-colors cursor-pointer"
                        >
                            Send Health Request
                        </button>
                    </form>
                </div>

                {/* Compare Nearby Services Card */}
                <div
                    id="compare-services"
                    className="rounded-xl bg-white border border-[#DCDAD2] p-6 sm:p-8 shadow-sm space-y-5"
                >
                    <div>
                        <h2 className="font-display text-2xl font-bold text-[#111917]">
                            {t.compareTitle}
                        </h2>
                        <p className="text-xs sm:text-sm text-[#5A6663] mt-1">
                            Search by place and need. With no tier picked, PulseLine ranks
                            Affordable first, then Government, then Private, closest first.
                        </p>
                    </div>

                    <form
                        onSubmit={(e) => {
                            e.preventDefault();
                            setHasSearched(true);
                        }}
                        className="space-y-4"
                    >
                        <div className="grid sm:grid-cols-12 gap-4">
                            <div className="sm:col-span-4">
                                <label className="block text-xs font-bold text-[#1D2725] mb-1.5">
                                    Your location
                                </label>
                                <input
                                    type="text"
                                    value={locationQuery}
                                    onChange={(e) => setLocationQuery(e.target.value)}
                                    placeholder="Town, area, or address"
                                    className="w-full h-10 rounded-md border border-[#C8CCC9] px-3 text-sm focus:outline-none focus:border-[#0B6660]"
                                />
                            </div>
                            <div className="sm:col-span-8">
                                <label className="block text-xs font-bold text-[#1D2725] mb-1.5">
                                    Symptoms or care needed
                                </label>
                                <input
                                    type="text"
                                    value={careQuery}
                                    onChange={(e) => setCareQuery(e.target.value)}
                                    placeholder="Describe what help you need"
                                    className="w-full h-10 rounded-md border border-[#C8CCC9] px-3 text-sm focus:outline-none focus:border-[#0B6660]"
                                />
                            </div>
                        </div>

                        <div className="grid sm:grid-cols-12 gap-4 items-end">
                            <div className="sm:col-span-4">
                                <label className="block text-xs font-bold text-[#1D2725] mb-1.5">
                                    Preferred facility type
                                </label>
                                <select
                                    value={searchFacilityType}
                                    onChange={(e) => setSearchFacilityType(e.target.value)}
                                    className="w-full h-10 rounded-md border border-[#C8CCC9] bg-white px-3 text-sm focus:outline-none focus:border-[#0B6660]"
                                >
                                    <option value="No preference">No preference</option>
                                    <option value="Clinic">Clinic</option>
                                    <option value="Doctor">Doctor</option>
                                    <option value="Hospital">Hospital</option>
                                    <option value="Nursing Home">Nursing Home</option>
                                </select>
                            </div>
                            <div className="sm:col-span-8">
                                <button
                                    type="submit"
                                    className="w-full h-10 rounded-md bg-[#0B6660] text-white text-sm font-semibold hover:bg-[#09534E] transition-colors cursor-pointer"
                                >
                                    Search services
                                </button>
                            </div>
                        </div>
                    </form>

                    {/* Search Results */}
                    {hasSearched && (
                        <div className="pt-4 border-t border-[#E6E4DC] space-y-3">
                            <div className="flex items-center justify-between text-xs text-[#5A6663]">
                                <span>
                                    Showing <strong>{rankedServices.length}</strong> facilities
                                    ranked Affordable → Government → Private
                                </span>
                                <button
                                    type="button"
                                    onClick={() => {
                                        setLocationQuery("");
                                        setCareQuery("");
                                        setSearchFacilityType("No preference");
                                        setHasSearched(false);
                                    }}
                                    className="text-[#0B6660] underline cursor-pointer"
                                >
                                    Reset
                                </button>
                            </div>

                            {rankedServices.length === 0 ? (
                                <p className="text-sm text-[#5A6663] py-3">
                                    No matching facilities found. Try broadening your location or
                                    symptom keywords.
                                </p>
                            ) : (
                                <div className="grid sm:grid-cols-2 gap-3">
                                    {rankedServices.map((svc) => (
                                        <div
                                            key={svc.id}
                                            className="rounded-lg border border-[#E2E4E1] bg-[#FAF9F5] p-4 flex flex-col justify-between gap-3"
                                        >
                                            <div>
                                                <div className="flex items-start justify-between gap-2">
                                                    <h3 className="font-bold text-sm text-[#111917]">
                                                        {svc.name}
                                                    </h3>
                                                    <span className="px-2 py-0.5 rounded-full text-[11px] font-semibold bg-[#DCF5EA] text-[#0B6660]">
                                                        {svc.tier}
                                                    </span>
                                                </div>
                                                <p className="text-xs text-[#5A6663] mt-1">
                                                    {svc.area} · {svc.facilityType} · {svc.distanceKm} km
                                                </p>
                                            </div>
                                            <button
                                                type="button"
                                                onClick={() => selectServiceForRequest(svc)}
                                                className="self-start text-xs font-semibold text-[#0B6660] hover:underline cursor-pointer"
                                            >
                                                Select &amp; Request →
                                            </button>
                                        </div>
                                    ))}
                                </div>
                            )}
                        </div>
                    )}
                </div>
            </div>
        </section>
    );
}