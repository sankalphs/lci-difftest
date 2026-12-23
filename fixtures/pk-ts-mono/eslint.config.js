import tseslint from "typescript-eslint";
export default tseslint.config(
  { ignores: ["**/dist/**", "packages/broken/**"] },
  ...tseslint.configs.recommended,
  { rules: { eqeqeq: "error", "no-console": ["warn", { allow: ["error"] }] } },
);
