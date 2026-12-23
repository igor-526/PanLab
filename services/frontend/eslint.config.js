import js from '@eslint/js'
import ts from 'typescript-eslint'
import hooks from 'eslint-plugin-react-hooks'

const restrict = (...patterns) => ['error', { patterns }]

export default [
  { ignores: ['dist/**', 'coverage/**', 'playwright-report/**', 'test-results/**', 'public/**'] },
  js.configs.recommended,
  ...ts.configs.recommended,
  {
    files: ['src/**/*.{ts,tsx}'],
    plugins: { 'react-hooks': hooks },
    rules: {
      'react-hooks/rules-of-hooks': 'error',
      'react-hooks/exhaustive-deps': 'error',
      '@typescript-eslint/consistent-type-imports': 'error',
    },
  },
  {
    files: ['src/{api,config,lib,ui,hooks,types}/**/*.{ts,tsx}'],
    rules: {
      'no-restricted-imports': restrict('@/features', '@/app', '**/features/**', '**/app/**'),
    },
  },
  {
    files: ['src/app/**/*.{ts,tsx}'],
    rules: { 'no-restricted-imports': restrict('@/features/*/**', '**/features/*/**', '@/api/**') },
  },
  {
    files: ['src/features/**/*.{ts,tsx}'],
    rules: {
      'no-restricted-imports': restrict(
        '@/app',
        '@/app/**',
        '@/features/*/**',
        '../../*/**',
        '../../../**',
      ),
    },
  },
  {
    files: ['src/features/*/{ui,app,hooks}/**/*.{ts,tsx}'],
    rules: {
      'no-restricted-imports': restrict(
        '@/app/**',
        '@/api/**',
        '@/features/*/**',
        '../../*/**',
        '../../../**',
      ),
    },
  },
  {
    files: ['src/{app,features,ui,hooks}/**/*.{ts,tsx}'],
    ignores: ['**/*.test.*'],
    rules: { 'no-restricted-globals': ['error', 'fetch', 'XMLHttpRequest'] },
  },
]
