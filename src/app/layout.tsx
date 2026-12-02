import { Analytics } from "@vercel/analytics/next";
import type { Metadata } from "next";
import "@fontsource/dm-sans/latin-400.css";
import "@fontsource/dm-sans/latin-600.css";
import "@fontsource/dm-serif-text/latin-400.css";
import "leaflet/dist/leaflet.css";
import "./style.css";
export const metadata: Metadata = {
  other: process.env.ATLAS_RELEASE ? { "atlas-release": process.env.ATLAS_RELEASE } : {},
  title: "Kißlegg · Isometrischer Ortsatlas",
  description:
    "Kißlegg im Allgäu als interaktive isometrische Karte. Vom Zellersee bis in die Dörfer reisen, Szenen beobachten und Ortsgeschichten entdecken.",
};
export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="de">
      <body>
        {children}
        {process.env.VERCEL === "1" && <Analytics />}
      </body>
    </html>
  );
}
