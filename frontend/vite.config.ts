import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5185,
    strictPort: true,
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8025',
        changeOrigin: true,
      },
      '/media': {
        target: 'http://127.0.0.1:8025',
        changeOrigin: true,
      },
    },
  },
});

// Proxies /api and /media to Django backend on port 8025
