/** Palette: charcoal-navy surfaces, warm-white text, one mint accent. */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        ink: { 950: "#0a0f16", 900: "#0e141d", 800: "#131b27", 700: "#1a2433", 600: "#243145" },
        paper: "#f1ede4",
        mute: "#8a97aa",
        faint: "#5a687c",
        accent: { DEFAULT: "#46d6b8", dim: "#46d6b81f", ink: "#06231d" },
        rose: { DEFAULT: "#e88a90", dim: "#e88a901f" },
        amber: { DEFAULT: "#e6b86a" },
      },
      fontFamily: { sans: ["Inter", "ui-sans-serif", "system-ui", "sans-serif"] },
      boxShadow: {
        panel: "0 1px 0 0 rgba(255,255,255,0.03) inset, 0 12px 32px -16px rgba(0,0,0,0.6)",
        phone: "0 40px 80px -30px rgba(0,0,0,0.8), 0 0 0 1px rgba(255,255,255,0.06)",
      },
      keyframes: {
        flash: { "0%": { backgroundColor: "rgba(70,214,184,0.22)" }, "100%": { backgroundColor: "transparent" } },
        flashRose: { "0%": { backgroundColor: "rgba(232,138,144,0.22)" }, "100%": { backgroundColor: "transparent" } },
        ring: { "0%": { transform: "scale(1)", opacity: "0.5" }, "100%": { transform: "scale(1.9)", opacity: "0" } },
      },
      animation: {
        flash: "flash 2.4s ease-out 1",
        flashRose: "flashRose 2.4s ease-out 1",
        ring: "ring 1.6s ease-out infinite",
      },
    },
  },
  plugins: [],
};
