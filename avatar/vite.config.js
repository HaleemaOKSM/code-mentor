import { defineConfig } from 'vite';

const proxy = {
  '/ws':  { target: 'ws://127.0.0.1:8000', ws: true },
  '/api': { target: 'http://127.0.0.1:8000', changeOrigin: true },
};

export default defineConfig({
  server: { host: '127.0.0.1', proxy },
  preview: { host: '127.0.0.1', proxy },
});