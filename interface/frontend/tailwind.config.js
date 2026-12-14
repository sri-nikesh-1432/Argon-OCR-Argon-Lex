/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        cream: "#FBF8F3",
        offwhite: "#F4EFE6",
        cognac: "#9A5B32",
        warmbrown: "#4E3424",
        maroon: "#6E2E35",
        garden: "#35684B",
        skyblue: "#4F83A8",
        ink: "#1E1B18",
      },
      fontFamily: {
        serif: ["Georgia", "Cambria", "Times New Roman", "serif"],
        sans: ["Inter", "system-ui", "sans-serif"],
        mono: ["JetBrains Mono", "Consolas", "monospace"],
      },
    },
  },
  plugins: [],
};
