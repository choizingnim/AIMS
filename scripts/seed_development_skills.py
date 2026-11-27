"""Add 50 identifiable, repeatable simulation packages through the local AIMS API."""

import io
import zipfile

import httpx
import yaml

from sbms.config import Settings

SOURCE = "aims-simulated-development"
SAMPLES = [
    (
        "api-contract-review",
        "Review API request and response contracts for consistency and compatibility.",
    ),
    (
        "api-documentation",
        "Draft API reference documentation with parameters and response examples.",
    ),
    ("api-error-design", "Define consistent API error codes, messages, and recovery guidance."),
    (
        "api-pagination-design",
        "Design pagination contracts for large collections and changing datasets.",
    ),
    (
        "architecture-summary",
        "Summarize service responsibilities, dependencies, and architectural decisions.",
    ),
    (
        "authentication-review",
        "Review authentication flows, session handling, and access boundaries.",
    ),
    ("backend-scaffold", "Plan a backend service structure with clear module responsibilities."),
    ("benchmark-plan", "Design reproducible benchmarks for latency, throughput, and memory usage."),
    (
        "branch-cleanup-plan",
        "Identify stale branches and prepare a reviewed repository cleanup plan.",
    ),
    (
        "bug-reproduction",
        "Turn a bug report into minimal reproduction steps and expected behavior.",
    ),
    (
        "cache-strategy",
        "Assess caching opportunities, expiration rules, and invalidation tradeoffs.",
    ),
    ("changelog-draft", "Organize release changes into concise notes for developers and users."),
    (
        "ci-pipeline-review",
        "Review build pipelines for reliability, runtime, and useful failure signals.",
    ),
    (
        "code-migration-plan",
        "Break a code migration into reversible steps and validation checkpoints.",
    ),
    (
        "codebase-onboarding",
        "Create an onboarding guide to the repository structure and local workflow.",
    ),
    ("commit-message-draft", "Summarize a change as a clear commit message with relevant context."),
    (
        "configuration-audit",
        "Inspect configuration defaults, environment overrides, and missing values.",
    ),
    (
        "container-review",
        "Review container definitions for reproducibility and runtime configuration.",
    ),
    (
        "database-index-review",
        "Assess query access patterns and propose indexes with measurable benefits.",
    ),
    (
        "database-migration-plan",
        "Prepare staged database migrations with rollback and integrity checks.",
    ),
    (
        "dependency-audit",
        "Inventory direct dependencies and identify outdated or redundant packages.",
    ),
    (
        "dependency-upgrade-plan",
        "Plan dependency upgrades with compatibility checks and focused tests.",
    ),
    (
        "design-token-audit",
        "Compare interface styles against shared color, spacing, and type tokens.",
    ),
    (
        "documentation-review",
        "Check developer documentation for clarity, accuracy, and working examples.",
    ),
    (
        "endpoint-test-plan",
        "Outline API tests for successful requests, invalid inputs, and edge cases.",
    ),
    (
        "error-trace-analysis",
        "Trace application errors through logs and identify likely failure paths.",
    ),
    ("feature-flag-plan", "Design feature flag rollout stages, ownership, and removal criteria."),
    (
        "frontend-accessibility",
        "Review keyboard navigation, focus behavior, and accessible interface names.",
    ),
    (
        "frontend-component-plan",
        "Specify reusable UI components with states, inputs, and interaction rules.",
    ),
    (
        "frontend-performance",
        "Review page loading, rendering work, and opportunities to reduce latency.",
    ),
    (
        "integration-test-plan",
        "Define integration tests across service boundaries and shared resources.",
    ),
    (
        "local-environment-guide",
        "Document a repeatable development setup and common troubleshooting steps.",
    ),
    (
        "log-schema-design",
        "Design useful structured logs with consistent fields and safe data handling.",
    ),
    (
        "memory-leak-investigation",
        "Build an investigation plan for growing memory usage and retained objects.",
    ),
    (
        "mock-data-builder",
        "Design realistic sample datasets with useful variations and edge cases.",
    ),
    (
        "observability-plan",
        "Select service metrics, traces, and alerts tied to expected user outcomes.",
    ),
    (
        "performance-budget",
        "Define measurable performance budgets and checks for critical workflows.",
    ),
    (
        "pull-request-summary",
        "Explain a code change, its user impact, and the evidence used to validate it.",
    ),
    (
        "query-optimization",
        "Review slow database queries and propose changes supported by query plans.",
    ),
    ("refactoring-plan", "Plan focused refactoring steps while preserving existing behavior."),
    (
        "release-checklist",
        "Prepare a release checklist covering validation, rollout, and recovery.",
    ),
    (
        "repository-health-review",
        "Review repository structure, maintenance signals, and contributor guidance.",
    ),
    (
        "responsive-layout-review",
        "Inspect layouts at common viewport sizes and identify overflow problems.",
    ),
    (
        "schema-validation",
        "Check data schemas for clear constraints, defaults, and validation errors.",
    ),
    (
        "security-test-plan",
        "Outline authorized application security tests and expected defensive behavior.",
    ),
    (
        "service-boundary-review",
        "Evaluate service boundaries, ownership, and unnecessary coupling.",
    ),
    (
        "technical-spec-draft",
        "Turn a feature request into a technical specification with acceptance criteria.",
    ),
    (
        "test-coverage-review",
        "Identify important untested behavior and prioritize meaningful regression tests.",
    ),
    (
        "typescript-type-review",
        "Review TypeScript models for unsafe assumptions and unclear type contracts.",
    ),
    (
        "webhook-integration-plan",
        "Design webhook handling with validation, retries, and duplicate protection.",
    ),
]


def build_package(name, description):
    frontmatter = yaml.safe_dump({"name": name, "description": description}, sort_keys=False)
    title = name.replace("-", " ").title()
    instructions = (
        f"# {title}\n\n"
        "This is a simulated Development skill for exploring the AIMS catalog.\n\n"
        f"## Objective\n\n{description}\n\n"
        "## Workflow\n\n"
        "1. Read the request and identify the relevant inputs, constraints, and success criteria.\n"
        "2. Inspect the supplied examples and document assumptions before proposing changes.\n"
        "3. Produce a focused recommendation with concrete steps and supporting evidence.\n"
        "4. Review edge cases and explain how the result can be validated.\n\n"
        "## Expected output\n\n"
        f"A concise {name.replace('-', ' ')} report with findings, recommended actions, "
        "and a verification checklist.\n"
    )
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("SKILL.md", f"---\n{frontmatter}---\n\n{instructions}")
        archive.writestr(
            "references/checklist.md",
            "# Review checklist\n\n- Scope is clear.\n- Assumptions are explicit.\n- Recommendations follow from supplied evidence.\n- Validation steps are reproducible.\n- Sample outputs are identified as simulated.\n",
        )
    return stream.getvalue()


def main():
    assert len(SAMPLES) == len({name for name, _ in SAMPLES}) == 50
    settings = Settings()
    headers = {"Authorization": f"Bearer {settings.api_key}"} if settings.api_key else {}
    with httpx.Client(
        base_url="http://127.0.0.1:8000", headers=headers, timeout=180, trust_env=False
    ) as client:
        existing = {}
        offset = 0
        while True:
            response = client.get(
                "/api/v1/skills",
                params={"namespace": "development", "limit": 200, "offset": offset},
            )
            response.raise_for_status()
            data = response.json()
            existing.update({item["name"]: item for item in data["items"]})
            offset += len(data["items"])
            if offset >= data["total"]:
                break
        added = 0
        for name, description in SAMPLES:
            if name in existing:
                if existing[name]["source"] != SOURCE:
                    raise RuntimeError(f"An unrelated skill already uses the name {name}")
                continue
            response = client.post(
                "/api/v1/skills/import",
                files={
                    "file": (f"{name}.zip", build_package(name, description), "application/zip")
                },
                data={
                    "namespace": "development",
                    "tags": "simulation,development",
                    "source": SOURCE,
                },
            )
            response.raise_for_status()
            added += 1
            print(f"Imported {added}: {name}", flush=True)
        print(
            f"Added {added} simulated Development skills; existing entries preserved.", flush=True
        )


if __name__ == "__main__":
    main()
