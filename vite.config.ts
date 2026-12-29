import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

// Relative base keeps assets working at a root domain and under /repo/ on GitHub Pages.
export default defineConfig({
  plugins: [react()],
  base: './',
  server: {
    host: '0.0.0.0',
    port: 3000,
    allowedHosts: [
      'qz2ft8ag06-3000.agent37.app',
      'pv-22820cd65b4c-a37l-0c02e553-dbb8-49d1-b5e3-f7c981d38479.freebuff.site',
    ],
  },
  preview: {
    host: '0.0.0.0',
    port: 3000,
    allowedHosts: [
      'qz2ft8ag06-3000.agent37.app',
      'pv-22820cd65b4c-a37l-0c02e553-dbb8-49d1-b5e3-f7c981d38479.freebuff.site',
    ],
  },
});
