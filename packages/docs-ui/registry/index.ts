import { fileURLToPath } from 'node:url';
import * as path from 'node:path';
import { createUIRegistry } from '../../docs-shared/registry.ts';

const dir = path.join(path.dirname(fileURLToPath(import.meta.url)), '../src');

export const registry = createUIRegistry({
  name: 'fumadocs/base-ui',
  dir,
  dependencies: {
    'docs-core': null,
    'docs-ui': null,
    react: null,
  },
  components: {
    'layouts/spacious': {
      unlisted: true,
      entry: ['layouts/spacious/index.tsx', 'layouts/spacious/page/index.tsx'],
    },
  },
});
