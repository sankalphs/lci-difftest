import { defineConfig } from 'vitest/config'
export default defineConfig({ test: { include: ['vt/**/*.test.ts'], coverage: { provider: 'v8', include: ['vt/*.ts'], reporter: ['text', 'json-summary', 'lcov'] } } })
