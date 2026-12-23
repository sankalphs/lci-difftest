import { defineConfig } from 'vite';
export default defineConfig(({ mode }) => ({
  base: process.env.GITHUB_ACTIONS ? '/' + process.env.GITHUB_REPOSITORY.split('/')[1] + '/' : '/',
  build: { manifest: true, chunkSizeWarningLimit: 5 },
  define: { __MODE__: JSON.stringify(mode) },
  test: { environment: 'jsdom', reporters: process.env.GITHUB_ACTIONS ? ['default', 'github-actions', 'junit'] : ['default'], outputFile: { junit: 'out/junit.xml' } },
}));
