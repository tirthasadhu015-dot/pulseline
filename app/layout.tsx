import type { Metadata } from "next";
import { IBM_Plex_Mono, Plus_Jakarta_Sans } from "next/font/google";
import "./globals.css";

const ibmPlexMono = IBM_Plex_Mono({
  subsets: ["latin"],
  weight: ["500", "600", "700"],
  variable: "--font-mono-display",
});

const plusJakarta = Plus_Jakarta_Sans({
  subsets: ["latin"],
  weight: ["400", "500", "600", "700"],
  variable: "--font-sans-body",
});

export const metadata: Metadata = {
  title: "PULSE LINE — Free Multilingual Care Routing",
  description:
    "Compare nearby clinics, hospitals and doctors in your own language, then send one health request and track it live for 10 minutes.",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html
      lang="en"
      className={`${ibmPlexMono.variable} ${plusJakarta.variable} scroll-smooth`}
    >
      <body className="bg-[#FAF8F1] text-[#111917] antialiased">
        {children}
      </body>
    </html>
  );
}