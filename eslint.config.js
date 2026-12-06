import js from '@eslint/js';

export default [
  { ignores: ['**/*.ts', 'node_modules/**'] },
  js.configs.recommended,
  { files: ['**/*.js'], languageOptions: { globals: { console: 'readonly' } } },
];
