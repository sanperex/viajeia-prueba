import colors from "tailwindcss/colors";

/** Paleta ViajaIA: fondo blanco + pasteles que invitan a viajar. */
/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        // Azul cielo pastel (superficies y acción principal)
        cielo: {
          50: "#F0F7FF", 100: "#E1EFFF", 200: "#C5E0FF", 300: "#9ACBFF", 400: "#62AAF5",
          500: "#3B8BE8", 600: "#2370D1", 700: "#1D5AAB", 800: "#1D4B88", 900: "#1C3F6E",
        },
        menta: colors.emerald, // #ECFDF5 = menta-50 (confirmaciones, etiquetas)
        durazno: colors.orange, // #FFF7ED = durazno-50 (precios, acentos cálidos)
        pizarra: colors.slate, // #1E293B = pizarra-800 (texto principal)
      },
      fontFamily: {
        sans: ["'Plus Jakarta Sans'", "system-ui", "sans-serif"],
        display: ["'Fraunces'", "Georgia", "serif"],
      },
      boxShadow: {
        soft: "0 1px 2px rgba(30, 41, 59, 0.04), 0 4px 16px -4px rgba(30, 41, 59, 0.08)",
        lift: "0 2px 4px rgba(30, 41, 59, 0.04), 0 16px 32px -12px rgba(35, 112, 209, 0.22)",
        ring: "0 0 0 4px rgba(59, 139, 232, 0.16)",
      },
      keyframes: {
        fadeUp: { "0%": { opacity: 0, transform: "translateY(8px)" }, "100%": { opacity: 1, transform: "translateY(0)" } },
        pop: { "0%": { opacity: 0, transform: "scale(0.96)" }, "100%": { opacity: 1, transform: "scale(1)" } },
        shimmer: { "0%": { backgroundPosition: "-400px 0" }, "100%": { backgroundPosition: "400px 0" } },
        pulseRing: { "0%": { transform: "scale(0.9)", opacity: 0.7 }, "100%": { transform: "scale(1.6)", opacity: 0 } },
        bounceDot: { "0%, 80%, 100%": { transform: "scale(0.6)", opacity: 0.4 }, "40%": { transform: "scale(1)", opacity: 1 } },
      },
      animation: {
        "fade-up": "fadeUp 0.4s cubic-bezier(0.22, 1, 0.36, 1) both",
        pop: "pop 0.2s cubic-bezier(0.22, 1, 0.36, 1) both",
        shimmer: "shimmer 1.4s linear infinite",
        "pulse-ring": "pulseRing 1.4s cubic-bezier(0.22, 1, 0.36, 1) infinite",
        "bounce-dot": "bounceDot 1.2s ease-in-out infinite",
      },
    },
  },
  plugins: [],
};
