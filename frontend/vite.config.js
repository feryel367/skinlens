import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    // Le navigateur parle seulement à Vite : pas besoin de configurer CORS.
    proxy: {
      '/api': 'http://localhost:8000',
      // Messagerie et notifications en temps réel.
      '/ws': { target: 'ws://localhost:8000', ws: true },
    },
  },
  test: {
    environment: 'jsdom',
    maxWorkers: 4, // au-delà, les processus de test dépassent leur délai de démarrage
    setupFiles: ['./src/test/setup.js'],
    reporters: ['default', 'junit'],
    outputFile: { junit: '../docs/qualite/rapports/vitest-junit.xml' },
  },
})
