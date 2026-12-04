import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
// base: the repo is served from GitHub Pages at
// https://praveens0310.github.io/fullstack-crypto-dashboard/
export default defineConfig({
  plugins: [react()],
  base: '/fullstack-crypto-dashboard/',
})
