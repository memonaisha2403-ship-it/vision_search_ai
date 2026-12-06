import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    host: '0.0.0.0',
    port: 5174,
    proxy: {
      '/api': process.env.CODEFORGE_API_TARGET ?? 'http://127.0.0.1:8001',
      '/health': process.env.CODEFORGE_API_TARGET ?? 'http://127.0.0.1:8001',
    },
  },
})
