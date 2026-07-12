import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "CodeTrials — Security and trust evidence for AI coding agents",
  description:
    "CodeTrials captures source-free telemetry from AI coding agents across GitHub, MCP, CI, and " +
    "agent workflows, detects risky behavior, validates controls, and generates signed trust " +
    "evidence — without storing source code, prompts, raw logs, diffs, repo names, URLs, or secrets.",
};

export default function RootLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en" className="dark">
      <body className="min-h-screen bg-bg font-sans text-ink antialiased">{children}</body>
    </html>
  );
}
