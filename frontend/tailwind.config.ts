import type { Config } from "tailwindcss";

// Dark graphite security-console palette. See docs/design/design-system.md.
const config: Config = {
  darkMode: "class",
  content: [
    "./app/**/*.{ts,tsx}",
    "./components/**/*.{ts,tsx}",
    "./lib/**/*.{ts,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        bg: {
          DEFAULT: "#070A0F",
          secondary: "#0B111A",
        },
        panel: {
          DEFAULT: "#101722",
          elevated: "#141D2B",
        },
        border: "#263244",
        ink: {
          DEFAULT: "#F4F7FB",
          secondary: "#A7B1C2",
          muted: "#657286",
        },
        cyan: "#36E4FF",
        good: "#38D996",
        warn: "#F5B849",
        crit: "#FF5C7A",
        violet: "#9B7CFF",
        info: "#6EA8FE",
      },
      borderRadius: {
        "2xl": "14px",
      },
      fontFamily: {
        sans: ["Inter", "Geist Sans", "system-ui", "-apple-system", "Segoe UI", "sans-serif"],
        mono: ["JetBrains Mono", "Geist Mono", "ui-monospace", "SFMono-Regular", "Menlo", "monospace"],
      },
      maxWidth: {
        content: "1120px",
      },
      keyframes: {
        "proof-pulse": {
          "0%, 100%": { boxShadow: "0 0 0 0 rgba(54,228,255,0)" },
          "50%": { boxShadow: "0 0 0 4px rgba(54,228,255,0.16)" },
        },
        "fade-up": {
          "0%": { opacity: "0", transform: "translateY(8px)" },
          "100%": { opacity: "1", transform: "translateY(0)" },
        },
      },
      animation: {
        "proof-pulse": "proof-pulse 2.4s ease-in-out infinite",
        "fade-up": "fade-up 0.4s ease-out both",
      },
    },
  },
  plugins: [],
};

export default config;
