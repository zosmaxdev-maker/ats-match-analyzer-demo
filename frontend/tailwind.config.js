/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        match: { green: "#22c55e", track: "#e5e7eb", red: "#ef4444", blue: "#3b82f6" },
      },
    },
  },
  plugins: [],
};
