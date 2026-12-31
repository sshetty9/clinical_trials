import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  // Read the project-root .env (shared with the backend); only VITE_* variables reach the browser.
  envDir: '..',
  server: {
    // Forward API calls to the FastAPI backend so the browser never needs Supabase keys.
    proxy: {
      '/api': 'http://localhost:8000',
    },
  },
})
