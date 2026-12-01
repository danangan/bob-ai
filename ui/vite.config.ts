import path from 'node:path'
import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

export default defineConfig({
  plugins: [react(), tailwindcss()],
  resolve: {
    alias: { '@': path.resolve(__dirname, './src') },
  },
  clearScreen: false,
  server: {
    // Must match devUrl in src-tauri/tauri.conf.json
    port: 3000,
    strictPort: true,
    watch: { ignored: ['**/src-tauri/**'] },
  },
})
