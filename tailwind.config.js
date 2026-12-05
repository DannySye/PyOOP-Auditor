/** @type {import('tailwindcss').Config} */
module.exports = {
  darkMode: "class",
  content: [
    "./src/pyoop_auditor/web/templates/**/*.html",
    "./src/pyoop_auditor/web/static/js/**/*.js"
  ],
  theme: {
    extend: {
      colors: {
        surface: "#0f172a",
        "surface-2": "#020617",
        line: "#1e293b",
        accent: "#6366f1",
        good: "#34d399",
        warn: "#fbbf24",
        bad: "#fb7185",
        info: "#38bdf8"
      },
      fontFamily: {
        sans: [
          "ui-sans-serif",
          "system-ui",
          "-apple-system",
          "BlinkMacSystemFont",
          "Segoe UI",
          "Roboto",
          "sans-serif"
        ],
        mono: [
          "ui-monospace",
          "SFMono-Regular",
          "Menlo",
          "Monaco",
          "Consolas",
          "monospace"
        ]
      }
    }
  },
  plugins: []
};
