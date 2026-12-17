import { getCollection } from 'astro:content';
import { llms, loader } from 'docs-core/source';
import { toFumadocsSource } from 'docs-astro/source';
import { docsRoute } from './docs-shared';

export const source = loader(
  toFumadocsSource(await getCollection('docs'), await getCollection('meta')),
  {
    baseUrl: docsRoute,
  },
);

export const docsLlms = llms(source, {
  renderPage: async (page) => `# ${page.data.title} (${page.url})

${await page.data.getText('processed')}`,
});
