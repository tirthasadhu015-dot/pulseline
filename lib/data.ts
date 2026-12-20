import { Booking, LangCode, NearbyService, Provider } from "./types";

export const TRANSLATIONS: Record<
    LangCode,
    {
        eyebrow: string;
        heroLine1: string;
        heroLine2: string;
        heroSub: string;
        ctaRequest: string;
        ctaCompare: string;
        helplineTitle: string;
        helplineSub: string;
        sendTitle: string;
        compareTitle: string;
    }
> = {
    EN: {
        eyebrow: "FREE MULTILINGUAL CARE ROUTING",
        heroLine1: "Find care",
        heroLine2: "near you",
        heroSub:
            "Compare nearby clinics, hospitals and doctors in your own language, then send one health request and track it live for 10 minutes.",
        ctaRequest: "Send Health Request",
        ctaCompare: "Compare nearby services",
        helplineTitle: "Pilot helpline",
        helplineSub:
            "No internet needed? Dial the pilot line for 3-language voice support. This pilot number maps to a future 1800 toll-free helpline.",
        sendTitle: "Send Health Request",
        compareTitle: "Compare nearby services",
    },
    BN: {
        eyebrow: "বিনামূল্যে বহুভাষিক স্বাস্থ্যসেবা রাউটিং",
        heroLine1: "আপনার কাছে",
        heroLine2: "চিকিৎসা খুঁজুন",
        heroSub:
            "আপনার নিজের ভাষায় কাছাকাছি ক্লিনিক, হাসপাতাল ও ডাক্তার তুলনা করুন, একটি স্বাস্থ্য অনুরোধ পাঠান এবং ১০ মিনিট লাইভ ট্র্যাক করুন।",
        ctaRequest: "স্বাস্থ্য অনুরোধ পাঠান",
        ctaCompare: "কাছাকাছি পরিষেবা তুলনা করুন",
        helplineTitle: "পাইলট হেল্পলাইন",
        helplineSub:
            "ইন্টারনেট নেই? ৩-ভাষার ভয়েস সহায়তার জন্য পাইলট লাইনে কল করুন। এই নম্বরটি ভবিষ্যতের ১৮০০ টোল-ফ্রি হেল্পলাইনে যুক্ত হবে।",
        sendTitle: "স্বাস্থ্য অনুরোধ পাঠান",
        compareTitle: "কাছাকাছি পরিষেবা তুলনা করুন",
    },
    HI: {
        eyebrow: "मुफ़्त बहुभाषी स्वास्थ्य सेवा रूटिंग",
        heroLine1: "अपने पास",
        heroLine2: "इलाज खोजें",
        heroSub:
            "अपनी भाषा में नजदीकी क्लिनिक, अस्पताल और डॉक्टर की तुलना करें, एक स्वास्थ्य अनुरोध भेजें और 10 मिनट तक लाइव ट्रैक करें।",
        ctaRequest: "स्वास्थ्य अनुरोध भेजें",
        ctaCompare: "नजदीकी सेवाएं तुलना करें",
        helplineTitle: "पायलट हेल्पलाइन",
        helplineSub:
            "इंटरनेट नहीं है? 3-भाषा वॉयस सहायता के लिए पायलट लाइन पर कॉल करें। यह नंबर भविष्य की 1800 टोल-फ्री हेल्पलाइन से जुड़ेगा।",
        sendTitle: "स्वास्थ्य अनुरोध भेजें",
        compareTitle: "नजदीकी सेवाएं तुलना करें",
    },
};

export const INITIAL_BOOKINGS: Booking[] = [
    {
        id: 5,
        patientName: "T. Sadhu",
        phoneMasked: "+91 ••••• •4507",
        channel: "Web",
        status: "Completed",
        language: "EN",
        symptoms: "cough",
        facilityPreference: "No preference",
        remainingSeconds: 600,
    },
];

export const INITIAL_PROVIDERS: Provider[] = [
    {
        id: "prov-1",
        name: "DR. Ashok",
        providerType: "Doctor",
        facilityType: "Private",
        tier: "Affordable",
        status: "Approved",
    },
];

export const NEARBY_SERVICES: NearbyService[] = [
    {
        id: "svc-1",
        name: "DR. Ashok Family Clinic",
        area: "Barasat, North 24 Parganas",
        facilityType: "Doctor",
        tier: "Affordable",
        distanceKm: 1.2,
        specialties: ["cough", "fever", "general", "pediatric"],
        languages: ["EN", "BN", "HI"],
    },
    {
        id: "svc-2",
        name: "Janata Primary Health Centre",
        area: "Madhyamgram",
        facilityType: "Clinic",
        tier: "Affordable",
        distanceKm: 2.4,
        specialties: ["fever", "maternal", "cold", "vaccination"],
        languages: ["BN", "HI"],
    },
    {
        id: "svc-3",
        name: "Sub-Divisional Government Hospital",
        area: "Barasat Station Road",
        facilityType: "Hospital",
        tier: "Government",
        distanceKm: 1.8,
        specialties: ["emergency", "cough", "injury", "general"],
        languages: ["EN", "BN", "HI"],
    },
    {
        id: "svc-4",
        name: "Green Valley Nursing Home",
        area: "Dum Dum",
        facilityType: "Nursing Home",
        tier: "Private",
        distanceKm: 3.1,
        specialties: ["cardiology", "surgery", "fever", "general"],
        languages: ["EN", "BN"],
    },
];