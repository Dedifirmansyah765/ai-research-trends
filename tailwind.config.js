export default {
  darkMode: 'class',
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: { extend: {
    fontFamily: { sans: ['"Inter Variable"', 'system-ui', 'sans-serif'] },
    colors: { navy: '#0F172A', brand: { DEFAULT: '#2563EB', light: '#60A5FA' }, mist: '#F8FAFC', slate2: '#64748B' },
  } },
}
