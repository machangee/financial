/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      // The design uses two loaded weights (400/600); font-medium maps to the
      // semibold cut so it stays the heaviest weight on the page.
      fontWeight: {
        medium: '600',
      },
    },
  },
  plugins: [],
}
