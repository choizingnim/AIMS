# Contributing

Use Python 3.12+ and `uv sync --frozen`. Run Ruff and pytest before submitting a pull request; include a regression test for changes to storage, security or retrieval behavior. Tests must not require a paid model API.

Keep skill content immutable across revisions. Never execute imported scripts. Preserve keyword-only operation when semantic infrastructure is unavailable. Document changes to API contracts and include a migration plan before changing the persisted schema.

Please avoid uploading private skill packages, credentials, model caches or database files. See `.gitignore`. Report security problems privately through GitHub's security reporting feature if enabled; otherwise contact the repository owner without posting exploit details publicly.
