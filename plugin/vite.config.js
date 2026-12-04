import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import { resolve } from 'path'

export default defineConfig({
  plugins: [react()],
  build: {
    rollupOptions: {
      input: {
        main: resolve(__dirname, 'index.html'),
        landing: resolve(__dirname, 'landing.html'),
      },
    },
  },
  server: {
    // OneDrive locks temp files → Vite watcher EBUSY crash. Ignore + don't die on locks.
    watch: {
      ignored: [
        '**/_bits/**',
        '**/node_modules/**',
        '**/.git/**',
        '**/dist/**',
      ],
      ignorePermissionErrors: true,
    },
  },
})
