/** @type {import('tailwindcss').Config} */
export default {
    content: [
      "./index.html",
      "./src/**/*.{js,ts,jsx,tsx}",
    ],
    // ✅ Tailwind v4 does not need theme.extend for animations
    // Animations are defined directly in CSS
  }