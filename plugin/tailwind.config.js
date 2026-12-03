/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        brand: {
          50: "#eef8f4",
          100: "#d8f0e6",
          500: "#0f766e",
          600: "#0d9488",
          700: "#0f766e",
          900: "#134e4a",
        },
        surface: {
          DEFAULT: "#f7f8fa",
          card: "#ffffff",
          border: "#e6e8ec",
          muted: "#6b7280",
          ink: "#111827",
        },
      },
      fontFamily: {
        sans: ['"Plus Jakarta Sans"', "ui-sans-serif", "system-ui", "sans-serif"],
        display: ['"DM Sans"', "ui-sans-serif", "system-ui", "sans-serif"],
      },
      boxShadow: {
        soft: "0 1px 2px rgba(16,24,40,0.04), 0 8px 24px rgba(16,24,40,0.06)",
      },
    },
  },
  plugins: [],
}
