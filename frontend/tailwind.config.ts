import type { Config } from 'tailwindcss';

export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        ink: '#0c1821',
        slate: '#1b2a41',
        sky: '#1e90ff',
        mint: '#4ecdc4',
        amber: '#f6ae2d',
        rose: '#ee4266'
      },
      boxShadow: {
        panel: '0 8px 30px rgba(8, 15, 30, 0.35)'
      }
    }
  },
  plugins: []
} satisfies Config;
