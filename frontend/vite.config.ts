import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  base: './', // bản build chạy được cả khi đặt dưới thư mục con
  plugins: [react(), tailwindcss()],
})
