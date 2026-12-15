import { createRequire } from "node:module";
const require = createRequire(import.meta.url);
const parser = require("@typescript-eslint/parser");
export default [{ files: ["**/*.js", "**/*.ts"], languageOptions: { parser, ecmaVersion: 2022, sourceType: "module" }, rules: { "no-eval": "error", "no-debugger": "error", "no-constant-condition": "error" } }];
