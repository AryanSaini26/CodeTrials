import next from "eslint-config-next";

const config = [
  ...next,
  {
    ignores: [
      "node_modules/**",
      ".next/**",
      "tests/**",
      "playwright.config.ts",
      "vitest.config.ts",
      "next-env.d.ts",
    ],
  },
];

export default config;
