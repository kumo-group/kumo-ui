import { defineConfig } from 'tsdown';
import { packageTranslationsPlugin } from '../../fumadocs-dev/packages/docs-shared/compile-package-translations.ts';
import { vendorPlugin } from '../../fumadocs-dev/packages/docs-shared/vendor-plugin.ts';

export default defineConfig({
  format: 'esm',
  target: 'es2023',
  entry: ['./src/index.tsx', './src/i18n.ts'],
  unbundle: true,
  ignoreWatch: ['src/.translations/**'],
  dts: {
    sourcemap: false,
  },
  platform: 'browser',
  plugins: [packageTranslationsPlugin(), vendorPlugin()],
  exports: {
    customExports: {
      './css/*': './css/*',
    },
  },
});
