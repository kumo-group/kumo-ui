import { asyncapiTranslations } from 'docs-asyncapi/i18n';
import { graphqlTranslations } from 'docs-graphql/i18n';
import { storyTranslations } from 'docs-story/i18n';
import { defineI18n } from 'docs-core/i18n';
import { openapiTranslations } from 'fumadocs-openapi/i18n';
import { uiTranslations } from 'docs-ui/i18n';
import { zhTW } from '../src/zh-tw';

const i18n = defineI18n({
  languages: ['en', 'cn'],
  defaultLanguage: 'en',
});

const t1 = i18n
  .translations()
  .extend(uiTranslations())
  .extend(openapiTranslations())
  .preset('cn', zhTW());

const t2 = i18n
  .translations()
  .extend(uiTranslations())
  .extend(openapiTranslations())
  .extend(asyncapiTranslations())
  .extend(graphqlTranslations())
  .extend(storyTranslations())
  .preset('cn', zhTW());

console.log(t1, t2);
