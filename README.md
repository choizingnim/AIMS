<div align="center">
  <img src="src/sbms/static/logo.png" alt="AIMS" width="190">
  <h1>Agent Infrastructure Management System</h1>
  <p><strong>Make organizational expertise discoverable, reusable, and versioned.</strong></p>
  <p>
    <a href="https://github.com/choizingnim/AIMS/actions/workflows/ci.yml"><img src="https://github.com/choizingnim/AIMS/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
    <a href="https://github.com/choizingnim/AIMS/releases"><img src="https://img.shields.io/github/v/release/choizingnim/AIMS?color=24292f" alt="Latest release"></a>
    <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-24292f" alt="MIT license"></a>
    <img src="https://img.shields.io/badge/Python-3.12%2B-24292f" alt="Python 3.12 or newer">
  </p>
  <p><strong>English</strong> · <a href="README.zh-CN.md">简体中文</a></p>
  <p><a href="#quick-start">Quick start</a> · <a href="#a-tour-of-the-workspace">Screenshots</a> · <a href="docs/api.md">API</a> · <a href="docs/architecture.md">Architecture</a> · <a href="docs/roadmap.md">Roadmap</a></p>
</div>

AIMS is a self-hosted workspace for organizing the capabilities that agents can reuse. It evolves **SBMS — SkillBase Management System** into a broader Agent infrastructure project, starting with a working, versioned Skill library.

**v0.3.0 delivers the AIMS interface and department-based Skill workspace.** Import standard skill packages, discover them with multilingual hybrid search, inspect their resources, and load a specific revision through the API or CLI. MCP, Agents, and unified Assets are future modules with placeholder pages in this release.

![AIMS home: platform introduction and navigation to Skills, MCP, Agents, and Assets](docs/images/aims-home.png)
*The home page introduces the platform's direction: reusable knowledge, capability lifecycle management, and organizational learning. Skills is the implemented module; the other module entries describe the expansion path.*

## What is available today?

| Area | Status | What this release provides |
|---|---|---|
| Skill library | Available | Standard ZIP import/export, instructions and resources, tags and source records |
| Version management | Available | Immutable content revisions, active-version switching, disable/deprecate, soft-delete and restore |
| Departments | Available | Seven department views, filtered listing/search and direct links to skill details |
| Capability discovery | Available | Keyword, multilingual semantic and RRF hybrid search; namespace/tag/department filters |
| Agent integration | Available | REST API, pinned revision loading, resource downloads and a runnable client example |
| Deployment | Available | Local SQLite or PostgreSQL + pgvector through Docker Compose; optional administrator API key |
| Overview analytics | Demonstration | Interactive department distribution and usage charts populated by simulated data |
| MCP / Agents / Assets | Planned | Navigation and placeholder pages; registry and governance backends are not implemented |

## Quick start

Install **Python 3.12+** and [uv](https://docs.astral.sh/uv/), then:

```bash
git clone https://github.com/choizingnim/AIMS.git
cd AIMS
uv sync --frozen
uv run aims serve
```

Open [the workspace](http://127.0.0.1:8000) or [interactive API documentation](http://127.0.0.1:8000/docs). The server creates local data in `.sbms/`.

In a second terminal, populate the library and try the retrieval flow:

```bash
# Import eight example skills and compare all three retrieval modes.
uv run python benchmarks/evaluate.py --seed

# Discover a capability across the demo library.
uv run aims search '从 PDF 报告中提取表格' --namespace demo

# Let an agent client load the selected skill's exact revision.
uv run python examples/agent_client.py
```

The first semantic operation downloads a multilingual embedding model of approximately **220 MB**. Inference then runs locally. For a keyword-only start, use `SBMS_EMBEDDING_PROVIDER=none uv run aims serve` and search with `--mode keyword`. After enabling embeddings, run `uv run aims reindex` to index existing revisions.

> **Compatibility:** the GitHub repository is now `choizingnim/AIMS`. The Python package (`sbms`), `SBMS_*` configuration variables and `.sbms/` data directory retain their original names. Both `aims` and `sbms` CLI commands work. Existing v0.2 data uses the same database schema.

## A tour of the workspace

### 1. Browse the organization

The department directory groups skills into Development, Operations, Marketing, Finance, Human Resources, Product and Sales. Select a department to browse its library; use Overview to explore the visualization concept.

![AIMS department overview with a usage curve and department distribution](docs/images/department-overview.png)

> **Demo data:** the screenshot's **10,000 skills**, **+12.8% growth**, department totals and invocation curve are simulated presentation data. They are not live telemetry, a measured deployment size, or evidence of a 10,000-skill performance benchmark. The actual skill list is backed by the API.

### 2. Find and inspect a skill

Inside a department, the responsive catalog provides search, filters and pagination. Open a skill to inspect its instructions, files and revision history; import a replacement package to create a new version.

![AIMS Development library with a three-column skill catalog, search and pagination](docs/images/skill-library.png)
*This screenshot includes the bundled examples and simulated Development packages. The optional command below adds 50 clearly labeled demonstration skills through the API; it does not add execution history.*

```bash
# Run against the local server after importing the eight examples.
uv run python scripts/seed_development_skills.py
```

New UI imports use the selected department as the namespace. Existing `demo` skills have a read-only department mapping, and other unassigned namespaces appear under Development. Departments currently organize the catalog; they are not access-control boundaries. The CLI and API still support global search without a department filter.

## From a task to a reusable capability

An agent queries the library with a task description, receives a small ranked set of summaries, chooses a skill, and loads its pinned revision. Supporting resources can be fetched individually when needed. Skill execution remains in the agent runtime.

```bash
# Import a real skill directory into a department.
uv run aims import ./my-skill --namespace development --tags review,code

# Search, publish a new revision, and export a historical package.
uv run aims search 'review an API change' --namespace development --limit 5
uv run aims import ./my-skill --skill-id SKILL_ID --tags review,code
uv run aims export SKILL_ID 1 ./skill-r1.zip
```

Replace `SKILL_ID` with the identifier returned by import or listing. Each revision upload provides the complete package, tags and source. See the [API guide](docs/api.md) for status changes, version switching and resource loading.

## Run with PostgreSQL

```bash
cp .env.example .env
docker compose up --build -d
```

Compose starts AIMS and PostgreSQL + pgvector, binding the application to `127.0.0.1:8000`. Packages, model cache and database data persist in named volumes. `docker compose down` preserves them; adding `-v` deletes them.

For shared deployments, configure `SBMS_API_KEY` and TLS. Authentication currently uses one administrator key; per-user roles and tenant isolation are planned. All settings, embedding-provider options and deployment details are in [Configuration](docs/configuration.md).

## Project structure

```text
src/sbms/             API, storage, package validation, embeddings, retrieval and CLI
  static/             AIMS interface, logo, fonts and browser assets
docs/                 Architecture, API, configuration, roadmap and verification
  images/             The three screenshots shown in this README
examples/             Eight example skills and the agent client
scripts/              Demo seeding and optional artwork tooling
benchmarks/           Bilingual retrieval smoke evaluation
tests/                Storage, search, authentication and department regression tests
```

The application remains a modular monolith. Skill identity, immutable revisions and rebuildable indexes are separate. SQLite uses FTS5 and in-process vector similarity; PostgreSQL uses full-text search and pgvector cosine distance. [Read the architecture](docs/architecture.md).

## Development and scope

```bash
uv sync --frozen
uv run ruff check .
uv run ruff format --check .
uv run pytest -q
uv build
```

CI runs the regression suite on SQLite and PostgreSQL. The [verification notes](docs/verification.md) distinguish automated tests, the original real-model smoke benchmark, and the simulated UI statistics.

This release uses exact vector retrieval and synchronous indexing. Large-library latency, concurrency and retrieval quality still need representative evaluation. Approval workflows, resource-level authorization, MCP connectivity, dependency resolution, execution feedback and automated evolution are on the [roadmap](docs/roadmap.md).

## Documentation

| Read | Purpose |
|---|---|
| [Architecture](docs/architecture.md) | Data ownership, package revisions, retrieval and department behavior |
| [API guide](docs/api.md) | Endpoints, filters and agent integration |
| [Configuration](docs/configuration.md) | Environment variables, model providers, deployment and compatibility |
| [Roadmap](docs/roadmap.md) | Delivered capabilities and the next implementation milestones |
| [Verification](docs/verification.md) | Test commands, measured results and their limits |
| [Changelog](CHANGELOG.md) | Evolution from SBMS v0.2 to AIMS v0.3 |

## License

[MIT](LICENSE) for project code and bundled example skills. Imported skills, dependencies and embedding models retain their own licenses. Bundled Geist font notices are included in [the font directory](src/sbms/static/fonts/geist/). Optional outlined artwork has separate [source and usage notes](src/sbms/static/home-type/README.md).
