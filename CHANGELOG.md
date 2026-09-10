# Changelog

## 0.2.0

- Detect Python, JavaScript/TypeScript, and mixed-language projects.
- Analyze nested Python manifests, `package.json`, and common JavaScript lock files.
- Detect Python and JavaScript/TypeScript test naming conventions.
- Apply language-specific `.gitignore` recommendations.
- Allow tracked `.env.example`, `.env.sample`, and `.env.template` files.
- Reduce credential false positives from variable flow and TypeScript annotations.
- Add `confidence` to findings and code/path suppression through `.project-finisher.toml`.
- Improve monorepo and generated-directory handling.

## 0.1.0

- Initial Python project scanner, scoring, terminal/JSON output, and safe `.gitignore` fixer.
