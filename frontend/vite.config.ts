import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

export default defineConfig({
  plugins: [react()],

  server: {
    proxy: {
      '/nexops-api': {
        target: process.env.NEXOPS_API_TARGET || 'http://127.0.0.1:8082',
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/nexops-api/, ''),
      },
    },
  },
})
