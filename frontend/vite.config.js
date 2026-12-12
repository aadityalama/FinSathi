import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],

  // Django only allows the React origin http://localhost:5173 (CORS + CSRF),
  // so always serve on exactly that host and port. strictPort stops Vite from
  // silently switching to 5174, which the backend would reject.
  server: { host: 'localhost', port: 5173, strictPort: true },
  preview: { host: 'localhost', port: 5173, strictPort: true },

  // Vitest settings (npm test)
  test: {
    environment: 'jsdom',
    setupFiles: './src/test/setup.js',
    css: false,
  },
})
