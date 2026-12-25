import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "QueuePilot",
  description: "Background Job Reliability & Recovery Platform",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body className="bg-slate-950 text-slate-100 antialiased">{children}</body>
    </html>
  );
}
