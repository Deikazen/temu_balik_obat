import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    // Teruskan panggilan /api dari dev server Vite ke backend Python.
    proxy: {
      '/api': 'http://127.0.0.1:8000',
    },
  },
})
