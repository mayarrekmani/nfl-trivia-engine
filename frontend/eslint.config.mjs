import { defineConfig, globalIgnores } from "eslint/config";
import nextVitals from "eslint-config-next/core-web-vitals";
import nextTs from "eslint-config-next/typescript";

export default defineConfig([
  ...nextVitals,
  ...nextTs,
  globalIgnores([".next/**", ".next-e2e/**", "out/**", "playwright-report/**", "test-results/**", "test-results-*/**", "next-env.d.ts"]),
  // R1014: no new text links. In-app links are <ButtonLink>, links to another site are <External>.
  // Only the navigation chrome below may use a bare link.
  {
    files: ["app/**/*.tsx", "components/**/*.tsx"],
    ignores: ["app/layout.tsx", "components/{ButtonLink,External,SiteHeader,HomeMenu}.tsx", "components/arcade/{Arcade,HudStatus}.tsx"],
    rules: {
      "no-restricted-syntax": ["error",
        { selector: "JSXOpeningElement[name.name=/^(a|Link)$/]", message: "Use <ButtonLink> (in-app) or <External> (another site), not a text link." },
        { selector: "JSXOpeningElement[name.name='External'] > JSXAttribute[name.name='href'] Literal[value=/^[/#]/]", message: "<External> is only for another site. Use <ButtonLink> in-app." },
      ],
      "no-restricted-imports": ["error", { paths: [{ name: "next/link", message: "Use <ButtonLink>." }] }],
    },
  },
]);
