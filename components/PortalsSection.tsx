"use client";

import React from "react";
import { Booking, Provider } from "@/lib/types";

interface PortalsSectionProps {
    bookings: Booking[];
    providers: Provider[];
    totalBookingsCount: number;
    claimedBookingsCount: number;
    onClaimBooking: (id: number) => void;
    onApproveProvider: (id: string) => void;
}

export function PortalsSection({
    bookings,
    providers,
    totalBookingsCount,
    claimedBookingsCount,
    onClaimBooking,
    onApproveProvider,
}: PortalsSectionProps) {
    const incomingBookings = bookings.filter((b) => b.status === "Incoming");
    const assignedBookings = bookings.filter((b) => b.status !== "Incoming");

    const pendingProvidersCount = providers.filter(
        (p) => p.status === "Pending"
    ).length;
    const approvedProvidersCount = providers.filter(
        (p) => p.status === "Approved"
    ).length;

    return (
        <section id="portals" className="bg-transparent py-14 md:py-20">
            <div className="max-w-5xl mx-auto px-4 sm:px-6 space-y-8">
                <div>
                    <p className="font-display text-[11px] font-bold tracking-[0.14em] uppercase text-[#0B6660]">
                        INSIDE THE PORTALS
                    </p>
                    <h2 className="font-display text-3xl sm:text-4xl font-bold text-[#111917] mt-2">
                        One queue, three portals
                    </h2>
                    <p className="text-xs sm:text-sm text-[#4A5E59] mt-2 max-w-xl leading-relaxed">
                        Providers see verified requests the moment they arrive. Admins check
                        every facility before it receives a single booking.
                    </p>
                </div>

                <div className="grid lg:grid-cols-2 gap-6 items-start">
                    {/* Left: Provider Portal */}
                    <div className="rounded-xl bg-[#F4FBF8] border border-[#CFE4DC] p-5 sm:p-6 space-y-4">
                        <div>
                            <p className="text-[11px] font-medium text-[#5B706B]">
                                PulseLine Provider Portal
                            </p>
                            <h3 className="font-display text-xl font-bold text-[#111917] mt-0.5">
                                DR. Ashok booking inbox
                            </h3>
                            <div className="mt-2 flex items-center gap-2 text-xs text-[#4A5E59]">
                                <span>Provider verification:</span>
                                <span className="px-2.5 py-0.5 rounded-full bg-[#D3F3E4] text-[#0B6660] font-semibold">
                                    Approved
                                </span>
                            </div>
                        </div>

                        {/* Incoming / Unclaimed Requests */}
                        <div className="rounded-lg bg-white border border-[#DCEAE4] p-4 space-y-3">
                            <h4 className="text-xs font-bold text-[#111917]">
                                Incoming / Unclaimed Requests
                            </h4>
                            {incomingBookings.length === 0 ? (
                                <p className="text-xs text-[#6B7A76]">
                                    No incoming or unclaimed requests for this facility right now.
                                </p>
                            ) : (
                                <div className="space-y-2.5">
                                    {incomingBookings.map((b) => (
                                        <div
                                            key={b.id}
                                            className="rounded-md border border-[#DCEAE4] bg-[#F9FCFB] p-3 flex flex-col sm:flex-row sm:items-center justify-between gap-2"
                                        >
                                            <div className="text-xs space-y-0.5">
                                                <p className="font-bold text-[#111917]">
                                                    Booking #{b.id} · {b.patientName}
                                                </p>
                                                <p className="text-[#5B706B]">
                                                    Symptoms: {b.symptoms} · Lang: {b.language}
                                                </p>
                                            </div>
                                            <button
                                                type="button"
                                                onClick={() => onClaimBooking(b.id)}
                                                className="px-3 py-1.5 rounded bg-[#0B6660] text-white text-xs font-semibold hover:bg-[#09534E] cursor-pointer shrink-0"
                                            >
                                                Claim request
                                            </button>
                                        </div>
                                    ))}
                                </div>
                            )}
                        </div>

                        {/* Assigned Bookings */}
                        <div className="rounded-lg bg-white border border-[#DCEAE4] p-4 space-y-3">
                            <h4 className="text-xs font-bold text-[#111917]">
                                Assigned Bookings
                            </h4>

                            <div className="space-y-3">
                                {assignedBookings.map((booking) => (
                                    <div
                                        key={booking.id}
                                        className="rounded-lg border border-[#E3ECE8] p-4 space-y-2.5 text-xs"
                                    >
                                        <div className="flex items-center justify-between">
                                            <span className="font-bold text-sm text-[#111917]">
                                                Booking #{booking.id}
                                            </span>
                                            <div className="flex items-center gap-1.5">
                                                <span className="px-2 py-0.5 rounded-full bg-[#E3EEFD] text-[#285EA8] font-semibold text-[11px]">
                                                    {booking.channel}
                                                </span>
                                                <span className="px-2 py-0.5 rounded-full bg-[#D3F3E4] text-[#0B6660] font-semibold text-[11px]">
                                                    {booking.status}
                                                </span>
                                            </div>
                                        </div>

                                        <p className="text-[#1D2725]">
                                            <strong>Patient:</strong> {booking.patientName}
                                        </p>
                                        <p className="text-[#1D2725]">
                                            <strong>Patient mobile:</strong>{" "}
                                            <span className="font-semibold text-[#0B6660] underline">
                                                {booking.phoneMasked}
                                            </span>
                                        </p>

                                        <div className="inline-block px-2.5 py-1 rounded bg-[#F7EFC7] text-[#6B5A12] font-semibold text-[11px]">
                                            Time remaining: 10:00
                                        </div>

                                        <div className="rounded bg-[#EFF4FA] p-2.5 text-[11px] text-[#4C6278] leading-relaxed">
                                            Outbound callbacks may use a rotating voice line. The
                                            verified mobile shown above remains the patient&apos;s
                                            contact number.
                                        </div>

                                        <div className="flex items-center gap-4 pt-1 text-[11px] text-[#4A5E59]">
                                            <span>
                                                <strong className="text-[#111917]">Language:</strong>{" "}
                                                {booking.language}
                                            </span>
                                            <span>
                                                <strong className="text-[#111917]">Symptoms:</strong>{" "}
                                                {booking.symptoms}
                                            </span>
                                        </div>
                                    </div>
                                ))}
                            </div>
                        </div>
                    </div>

                    {/* Right: Admin Portal */}
                    <div
                        id="admin-portal"
                        className="rounded-xl bg-[#F4FBF8] border border-[#CFE4DC] p-5 sm:p-6 space-y-4"
                    >
                        <div>
                            <p className="text-[11px] font-medium text-[#5B706B]">
                                PulseLine Admin Portal
                            </p>
                            <h3 className="font-display text-xl font-bold text-[#111917] mt-0.5">
                                Facility verification and tier audit
                            </h3>
                            <p className="text-xs text-[#5B706B] mt-1">
                                Review provider applications, confirm facility tier tags, and
                                monitor booking activity.
                            </p>
                        </div>

                        {/* KPI Grid */}
                        <div className="grid grid-cols-2 gap-3">
                            {[
                                { label: "Pending providers", value: pendingProvidersCount },
                                { label: "Approved providers", value: approvedProvidersCount },
                                { label: "Total bookings", value: totalBookingsCount },
                                { label: "Claimed bookings", value: claimedBookingsCount },
                            ].map((stat) => (
                                <div
                                    key={stat.label}
                                    className="rounded-lg bg-white border border-[#DCEAE4] p-4"
                                >
                                    <p className="text-xs font-bold text-[#1D2725]">
                                        {stat.label}
                                    </p>
                                    <p className="font-display text-2xl font-bold text-[#0B6660] mt-1.5">
                                        {stat.value}
                                    </p>
                                </div>
                            ))}
                        </div>

                        {/* Facilities & Provider Applications */}
                        <div className="rounded-lg bg-white border border-[#DCEAE4] p-4 space-y-3">
                            <h4 className="text-xs font-bold text-[#111917]">
                                Facilities and provider applications
                            </h4>

                            <div className="space-y-3">
                                {providers.map((provider) => (
                                    <div
                                        key={provider.id}
                                        className="rounded-lg border border-[#E3ECE8] p-4 space-y-2.5 text-xs"
                                    >
                                        <div className="flex items-center justify-between gap-2">
                                            <span className="font-bold text-sm text-[#111917]">
                                                {provider.name}
                                            </span>
                                            <div className="flex items-center gap-2">
                                                <span
                                                    className={`px-2.5 py-0.5 rounded-full font-semibold text-[11px] ${provider.status === "Approved"
                                                        ? "bg-[#D3F3E4] text-[#0B6660]"
                                                        : "bg-[#FCECC9] text-[#8A5A00]"
                                                        }`}
                                                >
                                                    {provider.status}
                                                </span>
                                                {provider.status === "Pending" && (
                                                    <button
                                                        type="button"
                                                        onClick={() => onApproveProvider(provider.id)}
                                                        className="px-2.5 py-0.5 rounded bg-[#0B6660] text-white font-semibold text-[11px] hover:bg-[#09534E] cursor-pointer"
                                                    >
                                                        Approve
                                                    </button>
                                                )}
                                            </div>
                                        </div>

                                        <div className="grid grid-cols-2 gap-y-2 pt-1 text-xs">
                                            <span className="text-[#5B706B]">Provider type</span>
                                            <span className="font-bold text-[#111917]">
                                                {provider.providerType}
                                            </span>

                                            <span className="text-[#5B706B]">Facility type</span>
                                            <span className="font-bold text-[#111917]">
                                                {provider.facilityType}
                                            </span>

                                            <span className="text-[#5B706B]">Tier tag</span>
                                            <div>
                                                <span className="px-2.5 py-0.5 rounded-full bg-[#D3F3E4] text-[#0B6660] font-semibold text-[11px]">
                                                    {provider.tier}
                                                </span>
                                            </div>
                                        </div>
                                    </div>
                                ))}
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        </section>
    );
}