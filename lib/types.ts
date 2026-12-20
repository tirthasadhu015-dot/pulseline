export type LangCode = "EN" | "BN" | "HI";

export type RoutingTier = "Affordable" | "Government" | "Private";

export interface Booking {
    id: number;
    patientName: string;
    phoneMasked: string;
    channel: "Web" | "Voice";
    status: "Incoming" | "Assigned" | "Completed";
    language: LangCode;
    symptoms: string;
    facilityPreference: string;
    remainingSeconds: number;
}

export interface Provider {
    id: string;
    name: string;
    providerType: string;
    facilityType: string;
    tier: RoutingTier;
    status: "Approved" | "Pending";
}

export interface NearbyService {
    id: string;
    name: string;
    area: string;
    facilityType: "Clinic" | "Hospital" | "Doctor" | "Nursing Home";
    tier: RoutingTier;
    distanceKm: number;
    specialties: string[];
    languages: LangCode[];
}