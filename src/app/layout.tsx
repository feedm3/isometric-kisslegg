import { Analytics } from "@vercel/analytics/next";
import type { Metadata } from "next";
import "@fontsource/dm-sans/latin-400.css";
import "@fontsource/dm-sans/latin-600.css";
import "@fontsource/dm-serif-text/latin-400.css";
import "leaflet/dist/leaflet.css";
import "./style.css";
import { mapAsset } from "../lib/map-asset";
import { siteUrl } from "../lib/site";

const title = "Kißlegg · Isometrischer Ortsatlas";
const description =
  "Kißlegg im Allgäu als interaktive isometrische Karte. Vom Zellersee bis in die Dörfer reisen, Szenen beobachten und Ortsgeschichten entdecken.";
// Icons, manifest and preview image carry their content version, so browsers keep them for good.
const share = {
  url: mapAsset("brand/share.jpg"),
  width: 1200,
  height: 630,
  alt: "Isometrische Karte der Ortsmitte von Kißlegg mit dem Neuen Schloss",
};
export const metadata: Metadata = {
  other: process.env.ATLAS_RELEASE ? { "atlas-release": process.env.ATLAS_RELEASE } : {},
  title,
  description,
  metadataBase: new URL(siteUrl),
  alternates: { canonical: "/" },
  icons: {
    icon: { url: mapAsset("brand/icon.svg"), type: "image/svg+xml" },
    apple: { url: mapAsset("brand/apple-touch-icon.png"), sizes: "180x180" },
  },
  manifest: mapAsset("brand/manifest.webmanifest"),
  openGraph: {
    type: "website",
    locale: "de_DE",
    url: "/",
    siteName: title,
    title,
    description,
    images: [share],
  },
  twitter: { card: "summary_large_image", title, description, images: [share] },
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
