import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        canvas: "#080b10",
        panel: "#111723",
        panelAlt: "#151d2a",
        line: "#243247",
        accent: "#79c4ff",
        muted: "#8ea0b7",
      },
    },
  },
  plugins: [],
};

export default config;
