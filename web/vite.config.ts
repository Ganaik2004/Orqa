/// <reference types="vitest/config" />
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  test: {
    environment: 'jsdom',
    setupFiles: './src/test/setup.ts',
    // Unit tests live in src; the e2e specs belong to Playwright only.
    include: ['src/**/*.{test,spec}.{ts,tsx}'],
    // Threads + a worker cap: fork-pool workers time out starting up on the
    // slow /mnt/c (drvfs) mount, and 5 parallel jsdom environments there
    // make it worse. Threads start cheaper and 4 workers is plenty.
    pool: 'threads',
    maxWorkers: 4,
    // One worker for all files: each worker pays a ~30s jsdom startup on
    // drvfs, and the pool's per-worker start timeout kills the last one.
    // Shared workers are what vitest itself recommends here; the store is
    // reset in beforeEach and every file re-mocks the api seam on load.
    isolate: false,
    // vitest 5 forces NODE_ENV=production in workers, which makes react-dom
    // load its production build (no `act`) and every render fail. Set it back
    // BEFORE any module loads.
    env: {
      NODE_ENV: 'test',
    },
  },
  server: {
    host: true,
    port: 5173,
    proxy: {
      // The page asks Vite, Vite asks the daemon. NO changeOrigin: the
      // daemon's origin policy compares Origin with Host, so Host must stay
      // the browser-facing one (localhost:5173). Module 8 dissects why.
      '/api': {
        // The drill overrides the target to reach an isolated daemon
        // (port 7422) while the learner's real one keeps port 7421.
        target: process.env.VITE_DAEMON_TARGET ?? 'http://127.0.0.1:7421',
      },
      // The socket dials the same origin. `ws: true` makes Vite forward the
      // WebSocket upgrade handshake too, so the P6 origin gate passes on the
      // socket exactly as it does for /api requests.
      '/ws': {
        target: process.env.VITE_DAEMON_TARGET ?? 'http://127.0.0.1:7421',
        ws: true,
      },
    },
  },
})
