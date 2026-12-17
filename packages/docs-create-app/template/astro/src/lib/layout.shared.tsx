import type { BaseLayoutProps } from 'docs-ui/layouts/docs-shared';
import { appName, gitConfig } from './docs-shared';

export function baseOptions(): BaseLayoutProps {
  return {
    nav: {
      // JSX supported
      title: appName,
    },
    githubUrl: `https://github.com/${gitConfig.user}/${gitConfig.repo}`,
  };
}
