import js from "@eslint/js";
import globals from "globals";

export default [
  { ignores: ["dist/**", "node_modules/**"] },
  {
    files: ["src/**/*.{js,jsx}"],
    languageOptions: {
      ecmaVersion: 2022,
      sourceType: "module",
      globals: { ...globals.browser },
      parserOptions: { ecmaFeatures: { jsx: true } },
    },
    rules: {
      ...js.configs.recommended.rules,
      // React import is not required with the automatic JSX runtime, and
      // component names in JSX count as used via no-unused-vars' jsx handling
      // is unavailable without the react plugin; keep the gate on real bugs.
      "no-unused-vars": ["error", { varsIgnorePattern: "^[A-Z]", args: "after-used" }],
    },
  },
];
