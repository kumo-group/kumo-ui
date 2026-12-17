import { fileURLToPath } from 'node:url';
import * as path from 'node:path';
import { createUIRegistry } from '../../docs-shared/registry.ts';

const dir = path.join(path.dirname(fileURLToPath(import.meta.url)), '../src');

export const registry = createUIRegistry({
  name: 'docs/radix-ui',
  dir,
  dependencies: {
    'docs-core': null,
    'docs-radix-ui': null,
    'fumadocs-ui': 'npm:docs-radix-ui',
    react: null,
  },
});
