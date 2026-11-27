# Roadmap

AIMS is evolving from SBMS, a versioned skill library, toward a shared management layer for Skills, MCP services, Agents and other AI assets. The current backend implements the Skill foundation. Broader platform descriptions express the product direction, not a claim that all asset types are already supported.

## Delivered

| Release | Scope |
|---|---|
| **SBMS v0.2** | Standard skill packages; immutable revisions; lifecycle states; namespaces and tags; keyword, multilingual semantic and hybrid retrieval; API and CLI; SQLite and PostgreSQL deployment |
| **AIMS v0.3** | Platform identity and home page; seven department workspaces; department-aware listing and search; direct skill-detail URLs; responsive catalog and illustrative overview; `aims` CLI alias; illustrated bilingual documentation |

MCP, Agents and Assets currently have placeholder pages. Department counts, usage curves and growth indicators are simulated UI data. There is no live execution analytics pipeline yet.

## Next: connect a capability to a real tool

The next milestone should complete one traceable integration path before expanding governance breadth:

1. **MCP registry:** record a service's identity, owner, transport, endpoint and tool metadata. Define credential references and connection boundaries before adding probing or calls.
2. **Skill dependencies:** declare and validate links from a skill revision to the tools and services it requires. Preserve immutable version references.
3. **Agent integration:** record which skill revision and tools an external runtime used, with a minimal run/result contract. Keep execution permissions in the runtime.
4. **Real observations:** derive usage counts from recorded events, distinguish successful and failed runs, and replace the illustrative charts only when their data source exists.

Acceptance should be demonstrated by a complete task: discover a skill, resolve its dependencies, load a pinned revision, and record the external runtime's result. These are planned capabilities, not v0.3 APIs.

## Then: reliable governance and operations

- Resource-level permissions, user roles, ownership, review/approval workflows and audit events.
- Schema migrations, background indexing, progress reporting and recovery from interrupted jobs.
- Dependency compatibility checks and consistent lifecycle policies across asset types.
- Evaluation datasets, explicit success criteria and human feedback tied to versions.

## Scale and learning

Evaluate retrieval quality, memory, latency and concurrency with representative 1k/10k/100k corpora before adopting approximate indexes or claiming scale. Compare filtered exact and ANN retrieval, document tradeoffs, and retain keyword-only operation.

Longer term, connect execution evidence and reviewed feedback to suggested skill improvements. Automated composition or evolution requires measured task outcomes and approval boundaries first. The long-term goal is reusable organizational expertise; the release sequence should be driven by verified behavior rather than navigation labels.
