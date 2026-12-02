/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'sans-serif'],
        display: ['Work Sans', 'Inter', 'sans-serif'],
        mono: ['JetBrains Mono', 'ui-monospace', 'SFMono-Regular', 'monospace'],
      },
      colors: {
        brand: {
          50: '#EEF4FF',
          100: '#DAE6FF',
          500: '#4175FC',
          600: '#084AF3',
          700: '#0F3BAC',
          800: '#012D9B',
          900: '#012371',
        },
        surface: {
          canvas: '#F6F7F8',
          subtle: '#F3F5F5',
          card: '#FFFFFF',
        },
        ink: {
          primary: '#14161D',
          secondary: '#494B51',
          muted: '#7C85A3',
        },
      },
      boxShadow: {
        card: '0 1px 2px 0 rgba(16, 18, 24, 0.04)',
        elevated: '0 4px 12px -2px rgba(16, 18, 24, 0.07), 0 1px 3px 0 rgba(16, 18, 24, 0.04)',
      },
    },
  },
  plugins: [],
};
