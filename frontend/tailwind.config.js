/** @type {import('tailwindcss').Config} */
export default {
  darkMode: "class",
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        navy: {
          950: "#090D16",
          900: "#0F1624",
          800: "#172033",
          700: "#1F2A44",
        },
        surface: {
          canvas: "#F7F8FA",
          subtle: "#F1F3F7",
          card: "#FFFFFF",
        },
        accent: {
          blue: "#2563EB",
          violet: "#6D28D9",
          cyan: "#0891B2",
        },
      },
      fontFamily: {
        sans: ["Inter", "-apple-system", "BlinkMacSystemFont", "Segoe UI", "sans-serif"],
        mono: ["JetBrains Mono", "ui-monospace", "SFMono-Regular", "monospace"],
      },
      boxShadow: {
        card: "0 1px 2px 0 rgba(15, 23, 42, 0.04)",
        elevated: "0 12px 32px -8px rgba(15, 23, 42, 0.12), 0 2px 6px -1px rgba(15, 23, 42, 0.05)",
      },
    },
  },
  plugins: [],
};
