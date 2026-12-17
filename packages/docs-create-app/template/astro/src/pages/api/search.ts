import type { APIRoute } from 'astro';
import { createFromSource } from 'docs-core/search/server';
import { source } from '@/lib/source';

const server = createFromSource(source, {
  // https://docs.orama.com/docs/orama-js/supported-languages
  language: 'english',
});

export const GET: APIRoute = () => server.staticGET();
