"use client";

import React, { useState } from "react";
import { FooterCta } from "@/components/FooterCta";
import { Hero } from "@/components/Hero";
import { JoinSection } from "@/components/JoinSection";
import { Navbar } from "@/components/Navbar";
import { PortalsSection } from "@/components/PortalsSection";
import { RequestAndSearch } from "@/components/RequestAndSearch";
import {
  AmbientOrbs,
  BackToTopButton,
  ScrollProgressBar,
  ScrollReveal,
} from "@/components/MotionPrimitives";
import { INITIAL_BOOKINGS, INITIAL_PROVIDERS } from "@/lib/data";
import { Booking, LangCode, Provider, RoutingTier } from "@/lib/types";

export default function HomePage() {
  const [language, setLanguage] = useState<LangCode>("EN");
  const [bookings, setBookings] = useState<Booking[]>(INITIAL_BOOKINGS);
  const [providers, setProviders] = useState<Provider[]>(INITIAL_PROVIDERS);
  const [totalBookingsCount, setTotalBookingsCount] = useState(5);
  const [claimedBookingsCount, setClaimedBookingsCount] = useState(2);
  const [userModalOpen, setUserModalOpen] = useState(false);
  const [toast, setToast] = useState<string | null>(null);

  const showToast = (msg: string) => {
    setToast(msg);
    setTimeout(() => setToast(null), 3500);
  };

  const handleCreateRequest = (payload: {
    patientName: string;
    phone: string;
    symptoms: string;
    facilityPreference: string;
    language: LangCode;
  }) => {
    const digits = payload.phone.replace(/\D/g, "");
    const last4 = digits.slice(-4) || "0000";
    const nextId = totalBookingsCount + 1;

    const newBooking: Booking = {
      id: nextId,
      patientName: payload.patientName,
      phoneMasked: `+91 ••••• •${last4}`,
      channel: "Web",
      status: "Incoming",
      language: payload.language,
      symptoms: payload.symptoms,
      facilityPreference: payload.facilityPreference,
      remainingSeconds: 600,
    };

    setBookings((prev) => [newBooking, ...prev]);
    setTotalBookingsCount((c) => c + 1);
    showToast(
      `Booking #${nextId} submitted as Pending Verification and routed to Provider Portal.`
    );
  };

  const handleClaimBooking = (id: number) => {
    setBookings((prev) =>
      prev.map((b) => (b.id === id ? { ...b, status: "Assigned" } : b))
    );
    setClaimedBookingsCount((c) => c + 1);
    showToast(`Booking #${id} claimed by DR. Ashok.`);
  };

  const handleRegisterProvider = (payload: {
    name: string;
    providerType: string;
    facilityType: string;
    tier: RoutingTier;
  }) => {
    const newProvider: Provider = {
      id: `prov-${Date.now()}`,
      name: payload.name,
      providerType: payload.providerType,
      facilityType: payload.facilityType,
      tier: payload.tier,
      status: "Pending",
    };
    setProviders((prev) => [newProvider, ...prev]);
    showToast(`${payload.name} submitted to Admin Portal for verification.`);
  };

  const handleApproveProvider = (id: string) => {
    setProviders((prev) =>
      prev.map((p) => (p.id === id ? { ...p, status: "Approved" } : p))
    );
    showToast("Provider approved and activated for routing.");
  };

  const handleLogin = (accountType: string, username: string) => {
    showToast(`Signed in as ${username} (${accountType}).`);
  };

  return (
    <div className="min-h-screen flex flex-col">
      <ScrollProgressBar />
      <BackToTopButton />

      <Navbar
        language={language}
        onApplyLanguage={(lang) => {
          setLanguage(lang);
          showToast(`Interface language switched to ${lang}.`);
        }}
        onOpenUserModal={() => setUserModalOpen(true)}
      />

      <main className="flex-1">
        <Hero language={language} onSelectLanguage={setLanguage} />

        <div className="bg-[#ECE9E2] overflow-x-clip">
          <ScrollReveal>
            <RequestAndSearch
              language={language}
              onCreateRequest={handleCreateRequest}
            />
          </ScrollReveal>
        </div>

        <div className="relative bg-[#E3F5EE] overflow-hidden">
          <AmbientOrbs variant="mint" />
          <ScrollReveal className="relative z-10">
            <PortalsSection
              bookings={bookings}
              providers={providers}
              totalBookingsCount={totalBookingsCount}
              claimedBookingsCount={claimedBookingsCount}
              onClaimBooking={handleClaimBooking}
              onApproveProvider={handleApproveProvider}
            />
          </ScrollReveal>
        </div>

        <div className="bg-[#ECE9E2] overflow-x-clip">
          <ScrollReveal>
            <JoinSection
              onRegisterProvider={handleRegisterProvider}
              onLogin={handleLogin}
              onOpenUserModal={() => setUserModalOpen(true)}
            />
          </ScrollReveal>
        </div>
      </main>

      <div className="bg-[#FAF8F1] overflow-x-clip">
        <ScrollReveal>
          <FooterCta onOpenUserModal={() => setUserModalOpen(true)} />
        </ScrollReveal>
      </div>

      {/* User Registration Modal */}
      {userModalOpen && (
        <div className="fixed inset-0 z-50 bg-black/45 flex items-center justify-center p-4">
          <div className="bg-white rounded-xl max-w-md w-full p-6 space-y-4 shadow-xl">
            <div className="flex items-center justify-between">
              <h3 className="font-display text-lg font-bold text-[#111917]">
                Create user account
              </h3>
              <button
                type="button"
                onClick={() => setUserModalOpen(false)}
                className="text-xs font-semibold text-[#5A6663] hover:text-[#111917] cursor-pointer"
              >
                Close ✕
              </button>
            </div>
            <form
              onSubmit={(e) => {
                e.preventDefault();
                setUserModalOpen(false);
                showToast("Patient account created. PulseLine is always free.");
              }}
              className="space-y-3"
            >
              <div>
                <label className="block text-xs font-bold mb-1">Full name</label>
                <input
                  type="text"
                  required
                  className="w-full h-10 rounded-md border border-[#C8CCC9] px-3 text-sm"
                />
              </div>
              <div>
                <label className="block text-xs font-bold mb-1">
                  Phone number
                </label>
                <input
                  type="tel"
                  required
                  placeholder="+91"
                  className="w-full h-10 rounded-md border border-[#C8CCC9] px-3 text-sm"
                />
              </div>
              <div>
                <label className="block text-xs font-bold mb-1">Password</label>
                <input
                  type="password"
                  required
                  className="w-full h-10 rounded-md border border-[#C8CCC9] px-3 text-sm"
                />
              </div>
              <button
                type="submit"
                className="w-full h-10 rounded-md bg-[#0B6660] text-white text-sm font-semibold hover:bg-[#09534E] cursor-pointer"
              >
                Create free account
              </button>
            </form>
          </div>
        </div>
      )}

      {/* Toast Notification */}
      {toast && (
        <div className="fixed bottom-5 right-5 z-50 rounded-lg bg-[#111917] text-white px-4 py-3 text-xs font-medium shadow-lg max-w-sm">
          {toast}
        </div>
      )}
    </div>
  );
}