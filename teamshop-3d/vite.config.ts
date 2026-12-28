import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import type { Plugin } from 'vite'
import { defineConfig } from 'vitest/config'
import react from '@vitejs/plugin-react'
import { parsePriceCsv } from './src/data/csv.ts'

/** Prüft katalog/preise-und-groessen.csv beim Build; Fehler brechen den Build ab. */
function katalogCsv(): Plugin {
  return {
    name: 'katalog-csv',
    buildStart() {
      const file = resolve(import.meta.dirname, 'katalog/preise-und-groessen.csv')
      this.addWatchFile(file)
      const rows = parsePriceCsv(readFileSync(file, 'utf8'))
      this.info?.(`preise-und-groessen.csv: ${rows.length} Zeilen gültig`)
    },
  }
}

export default defineConfig({
  plugins: [react(), katalogCsv()],
  build: {
    target: 'es2022',
    chunkSizeWarningLimit: 1400,
    rolldownOptions: {
      input: { main: resolve(import.meta.dirname, 'index.html'), qa: resolve(import.meta.dirname, 'qa.html') },
    },
  },
  test: {
    environment: 'jsdom',
    include: ['tests/unit/**/*.test.{ts,tsx}'],
  },
})
