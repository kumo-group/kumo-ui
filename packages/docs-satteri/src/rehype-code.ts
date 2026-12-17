import type { ShikiTransformer } from '@shikijs/types';
import type { Highlighter } from 'docs-core/highlight';
import {
  rehypeCode as createRehypeCodeTransformer,
  type RehypeCodeOptions,
} from 'docs-core/mdx-plugins/rehype-code';
import {
  rehypeCodeFromHighlighter as createHighlighterTransformer,
  type RehypeCodeFromHighlighterOptions,
} from 'docs-core/mdx-plugins/rehype-code.core';
import { highlightPlugin } from './utils';

export type { RehypeCodeOptions } from 'docs-core/mdx-plugins/rehype-code';
export type { RehypeCodeFromHighlighterOptions } from 'docs-core/mdx-plugins/rehype-code.core';

export function rehypeCode(options: Partial<RehypeCodeOptions> = {}) {
  return highlightPlugin('rehype-code', createRehypeCodeTransformer(options), options);
}

/**
 * Highlight code blocks, a function is created with the transformers of Fumadocs.
 */
export function rehypeCodeFromHighlighter(
  highlighter: Highlighter | ((options: { transformers: ShikiTransformer[] }) => Highlighter),
  options: RehypeCodeFromHighlighterOptions = {},
) {
  return highlightPlugin(
    'rehype-code',
    createHighlighterTransformer(highlighter, options),
    options,
  );
}
