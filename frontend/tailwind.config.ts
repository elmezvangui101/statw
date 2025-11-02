import type { Config } from 'tailwindcss'

const config: Config = {
  content: [
    './pages/**/*.{js,ts,jsx,tsx,mdx}',
    './components/**/*.{js,ts,jsx,tsx,mdx}',
    './app/**/*.{js,ts,jsx,tsx,mdx}',
  ],
  theme: {
    extend: {
      colors: {
        primary: {
          DEFAULT: '#FE5000',
          dark: '#CC4000',
          light: '#FF7633',
        },
        secondary: {
          DEFAULT: '#1D2951',
          dark: '#151F3D',
        },
        accent: {
          DEFAULT: '#00B2A9',
          dark: '#008E87',
        },
      },
      fontFamily: {
        sans: ['Inter', 'ui-sans-serif', 'system-ui', 'sans-serif'],
        mono: ['JetBrains Mono', 'Roboto Mono', 'ui-monospace', 'monospace'],
      },
    },
  },
  plugins: [],
}
export default config
