import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue2'
import tailwindcss from 'tailwindcss'

export default defineConfig({
  plugins: [vue()],
  css: { postcss: { plugins: [tailwindcss()] } },
  base: './',
  server: { port: 5173 },
})
