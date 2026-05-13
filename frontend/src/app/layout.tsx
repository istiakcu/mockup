import type { Metadata } from "next";

import "./globals.css";

export const metadata: Metadata = {
  title: "Projecraft",
  description: "Planar mockup compositing workspace",
};

type RootLayoutProps = {
  children: React.ReactNode;
};

export default function RootLayout({ children }: RootLayoutProps) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
