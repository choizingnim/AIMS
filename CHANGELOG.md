# Changelog

## 0.3.0 — 2026-11-27

AIMS (Agent Infrastructure Management System) introduces a departmental workspace around the existing Skill foundation. The GitHub repository is now `choizingnim/AIMS`; the Python package retains the `sbms` name for compatibility.

- New platform home, seven department views, responsive skill catalog and dedicated skill-detail routes.
- Department filtering for list and search APIs, with read-only grouping of existing demo skills and no database schema change.
- Interactive overview charts with simulated data, plus an optional script for 50 labeled Development demo packages.
- AIMS branding, bundled interface assets and font notices; MCP, Agents and Assets placeholder pages.
- New `aims` CLI alias alongside `sbms`, updated API metadata and container startup command.
- Reorganized English and Chinese READMEs with three supplied screenshots, clear feature status, configuration guide, architecture notes and revised roadmap.
- Department filtering, pagination, legacy grouping and direct-navigation regression coverage.

The overview is a demonstration, not live analytics. MCP registration, Agent execution tracking, asset dependencies, RBAC and evaluation workflows remain planned.

## 0.2.0 — 2026-11-25

Initial public release, including v0.1 management foundations and v0.2 retrieval features.

- Standard skill ZIP import/export with immutable revisions and source/digest records.
- CRUD, namespaces, tags, status changes, soft deletion, restoration and version switching.
- SQLite FTS5 / PostgreSQL full-text, multilingual semantic retrieval and RRF hybrid ranking.
- FastEmbed local model and configurable OpenAI-compatible embedding service.
- Browser interface, CLI, REST API, pinned resource loading and agent example.
- Docker Compose with PostgreSQL + pgvector, locked dependencies and CI.
- Regression tests and an eight-skill bilingual retrieval smoke benchmark.
