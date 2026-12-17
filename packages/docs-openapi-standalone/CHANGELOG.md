## docs-openapi-standalone@0.1.3

### Smaller API pages

- API pages ship about 4 KB less JavaScript (gzipped).

## docs-openapi-standalone@0.1.2

### Bring your own highlighter

Shiki stays the default, and isn't loaded when you highlight code with another highlighter.

- `docs-core/highlight` exports a `Highlighter` interface, created with `createHighlights()` from `docs-core/highlight/highlights` (`@pierre/highlights`) or `createShikiHighlighter()` from `docs-core/highlight/shiki`, `override()` creates one with other options.
- `rehypeCodeFromHighlighter` from `docs-core/mdx-plugins/rehype-code.core` highlights code blocks with a highlighter, or a function creating one with the transformers of Fumadocs. `createRehypeCode` is deprecated, Sätteri has `rehypeCodeFromHighlighter` in `docs-satteri/rehype-code`. Pass `transformerTwoslash()` in its `transformers` option to analyze Twoslash blocks in batches.
- `createServerCodeBlock()` and `createDynamicCodeBlock()` in Fumadocs UI create code blocks from a highlighter. Dynamic code blocks are highlighted on the server too.
- `toJsx()` from `docs-core/utils/hast-to-jsx` converts hast into React elements like `toJsxRuntime()` of `hast-util-to-jsx-runtime`, MDX nodes through an `evaluator`, over 10x faster on highlighted code, whose spans render as one HTML string. Every Fumadocs renderer uses it, `hast-util-to-jsx-runtime` is no longer a dependency.
- Twoslash loads the languages of code blocks in popups before highlighting, an unknown language there no longer fails the code block.
- OpenAPI Standalone highlights code blocks with Highlights, in its server-rendered pages too.
- The page factories of OpenAPI, GraphQL and AsyncAPI, type tables, `createPython()`, `createPythonComponents()`, `localHtml()` and the shadcn `createSnippet()` take a `highlighter`.
- Deprecated `shiki` and `shikiOptions` of the API pages and `shiki` of type tables, pass a `highlighter` instead.
- Integrations require `docs-core` 16.17.8, the API pages and shadcn also require `docs-ui` 16.17.8.

## docs-openapi-standalone@0.1.1

### Faster static builds

- With at least 200 pages, `generateStatic()` renders them in worker threads, up to half the logical cores.

## docs-openapi-standalone@0.1.0

### New package: `docs-openapi-standalone`

- `generateStatic()` writes API docs of OpenAPI documents as static HTML files.
- `createApp()` from `docs-openapi-standalone/hono` serves them from a Hono app.
- `npx docs-openapi-standalone build` and `serve` take documents or a `fumadocs-openapi.config.ts` file.
