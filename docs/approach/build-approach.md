# Build Approach - Attestra Data & AI GRCAP Platform

> **Related:** [Platform README](../README.md) · [Interdependencies](../integration/interdependencies.md)
> **Coverage:** [Governance](../coverage/01-governance-coverage.md) · [Risk](../coverage/02-risk-coverage.md) · [Compliance](../coverage/03-compliance-coverage.md) · [Audit](../coverage/04-audit-coverage.md) · [Privacy](../coverage/05-privacy-coverage.md)

This document explains **how** to build the five solutions as one platform: the architecture principles, shared services, technology choices, security model, delivery phases and team.

---

## 1. Architecture principles

| # | Principle | What it means in practice |
|---|-----------|---------------------------|
| P1 | **One platform, five lenses** | Governance, Risk, Compliance, Audit and Privacy are UI and domain modules over **one shared object model**. They never keep private copies of assets, controls or evidence. |
| P2 | **Inventory is the spine** | Every risk, control, DPIA, finding and log links to an asset URN from the Governance inventory. No orphan records. |
| P3 | **Test once, comply many** | One Unified Control Framework, one evidence store, mapped many-to-many to frameworks. |
| P4 | **Event-driven interdependency** | Modules talk through domain events (for example `asset.classified`, `control.failed`), not point-to-point calls, so they stay loosely coupled. |
| P5 | **Automate evidence, keep humans for judgement** | Connectors and policy-as-code collect facts; people approve, accept risk and give opinions. |
| P6 | **Immutable by default** | Approvals, evidence and audit logs are append-only, hashed and stored on WORM storage. |
| P7 | **Standards as data** | Frameworks, taxonomies and questionnaires are versioned content (OSCAL / JSON), not code. Updating content needs no redeploy. |
| P8 | **Three Lines separation** | RBAC and segregation of duties (SoD) enforce independence between 1st, 2nd and 3rd lines. |
| P9 | **API-first and open** | Every UI action is available via a public API; OpenAPI 3.1, webhooks, OpenLineage, OSCAL, CycloneDX. |
| P10 | **Govern our own AI** | AI features inside Attestra (LLM assistants) are registered, risk-assessed and logged in Attestra itself. |

## 2. Reference architecture

```mermaid
flowchart TB
    subgraph L1["Experience layer"]
        WEB[Web app - React/Next.js<br/>Pages: /governance /risk /compliance /audit /privacy]
        PORTAL[External portals<br/>Auditor · Regulator · Data subject]
        APIGW[API Gateway<br/>REST + GraphQL BFF + Webhooks]
    end

    subgraph L2["Domain modules (bounded contexts)"]
        GOV[Governance]
        RSK[Risk]
        CMP[Compliance]
        AUD[Audit]
        PRV[Privacy]
    end

    subgraph L3["Shared platform services"]
        INV[Inventory & Graph Service]
        UCF[Control & Obligation Service]
        EVD[Evidence Service]
        ISS[Issue Service]
        WF[Workflow Engine - Temporal]
        ASM[Assessment / Questionnaire Engine]
        POL[Policy Engine - OPA / Cedar]
        NOTIF[Notification Service]
        RPT[Reporting & Analytics]
        AILOG[Audit Log Service - hash-chained]
        AISVC[AI Assist Service - LLM gateway]
        CONTENT[Content Service - frameworks, taxonomies]
    end

    subgraph L4["Integration layer"]
        CONN[Connector Framework<br/>pull · push · stream]
        BUS[[Event Bus - Kafka]]
    end

    subgraph L5["Data layer"]
        PG[(PostgreSQL<br/>transactional, RLS per tenant)]
        GDB[(Graph DB<br/>Neo4j / Neptune)]
        OS[(OpenSearch<br/>search + logs)]
        OBJ[(Object storage<br/>S3 Object Lock / WORM)]
        WH[(Analytics store<br/>ClickHouse / Iceberg)]
        VEC[(pgvector<br/>semantic search)]
    end

    L1 --> APIGW --> L2
    L2 --> L3
    L3 --> L5
    CONN --> BUS --> L2
    L2 <--> BUS
```

### 2.1 Architecture style: modular monolith plus selected services

Start the five domain modules as a **modular monolith**: one deployable unit with strict module boundaries enforced by package rules and contract tests. This avoids early distributed-system overhead while the domain model is still changing.

Run these as **separate services from day one**, because they have different scaling, security or isolation needs:

| Service | Why separate |
|---------|--------------|
| Connector workers | Many, bursty, credential-heavy; isolated network egress |
| Evidence service | WORM storage, integrity guarantees, large binaries |
| Audit log service | Append-only, independence from the app (users who can edit the app must not be able to alter the log) |
| AI Assist service | GPU/LLM cost control, prompt logging, model routing |
| Workflow engine (Temporal) | Long-running, durable workflows (90-day remediation, DSAR timers) |

Extract a domain module into its own service only when scaling or team ownership requires it. Event contracts make that extraction low-risk.

## 3. Shared platform services (built once, used by all five modules)

| Service | Responsibilities | Used by |
|---------|------------------|---------|
| **Inventory & Graph** | Asset registry with URNs (`urn:pramaan:<tenant>:<type>:<id>`), relationships, lineage, classification tags; graph queries (impact, blast radius, data map) | All |
| **Control & Obligation** | Frameworks, requirements, obligations, UCF controls, cross-walks, applicability rules | CMP (owner), GOV, RSK, AUD, PRV |
| **Assessment Engine** | Versioned questionnaires with branching logic, scoring, reuse of answers across assessments (DPIA ↔ AI risk ↔ FRIA) | RSK, PRV, CMP, GOV, AUD |
| **Workflow & Approvals** | BPMN-like workflows on Temporal: stage gates, approvals, SLAs, escalations, delegation | All |
| **Issue Service** | One `Issue` model with subtypes (Finding, Deficiency, Privacy Issue, Risk Issue, Quality Incident), remediation, validation | All |
| **Evidence Service** | Upload or automated collection, SHA-256 hashing, WORM storage, freshness, linking to controls, tests and workpapers | CMP, AUD, PRV, GOV |
| **Policy Engine** | Policy-as-code evaluation (OPA/Rego or Cedar); decisions logged; push-down to platforms | GOV, CMP, PRV |
| **Audit Log** | Hash-chained, append-only log of every mutating action; anchoring; SIEM export | AUD (owner), all write to it |
| **Notification** | Email, Slack/Teams, in-app, digest; templated | All |
| **Reporting & Analytics** | Metric store (KPI/KRI), dashboards, board packs, scheduled exports | All |
| **Content Service** | Versioned framework catalogues (OSCAL), risk taxonomies, threat libraries, templates; tenant overrides | All |
| **AI Assist** | LLM features (see §8), with prompt and response logging and guardrails | All |
| **Identity & Access** | OIDC/SAML SSO, SCIM provisioning, RBAC + ABAC + relationship-based authorisation, SoD rules | All |

## 4. Data architecture

### 4.1 Storage strategy

| Store | Holds | Why |
|-------|-------|-----|
| **PostgreSQL 16+** | Transactional records: risks, controls, assessments, DSARs, engagements, workflows | ACID, row-level security for multi-tenancy, mature |
| **Graph DB** (Neo4j, or Amazon Neptune; Apache AGE on Postgres for small deployments) | Asset relationships, lineage, control ↔ obligation ↔ risk ↔ asset graph | Impact analysis and data-map traversals are graph queries |
| **OpenSearch** | Full-text search over all objects; log search | Unified search bar across modules |
| **Object storage with Object Lock** | Evidence files, audit log segments, reports | Immutability, retention, cost |
| **Analytics store** (ClickHouse, or Iceberg on the lakehouse) | KRI time series, telemetry, metric history | High-volume time series; trend dashboards |
| **pgvector** | Embeddings for semantic search and obligation ↔ control matching | Keeps the stack simple |

### 4.2 Canonical object model (abridged)

The shared object model is in [Interdependencies §2](../integration/interdependencies.md#2-shared-object-model). Rules:
- Every object has a URN, `tenant_id`, `created_by`, `created_at`, `version`, and is soft-deleted only.
- Cross-module links are **typed relationships** in the graph (for example `Risk -[MITIGATED_BY]-> Control`), mirrored as foreign keys where transactional integrity matters.
- Each object has exactly **one owning module**. Other modules read it and add links but do not edit the owner's fields.

### 4.3 Change data capture

All writes publish domain events via the **transactional outbox pattern** (outbox table → Debezium → Kafka), so an event is published exactly when its database change commits.

## 5. Recommended technology stack

| Layer | Recommendation | Alternatives |
|-------|----------------|--------------|
| Frontend | React 18 + TypeScript + Next.js; TanStack Query; component library on Radix + Tailwind; graph visualisation with Cytoscape.js / React Flow; charts with ECharts | Angular |
| Core API | **Kotlin/Java (Spring Boot 3)** or **TypeScript (NestJS)** for domain modules | .NET 8 |
| AI and connector services | **Python 3.12 (FastAPI)**, which has the richest ML, data and LLM ecosystem | - |
| API | REST (OpenAPI 3.1) public API; GraphQL BFF for the UI; webhooks; gRPC internally where needed | - |
| Workflow | **Temporal** | Camunda 8 |
| Events | **Apache Kafka** (MSK / Confluent) + Schema Registry (Avro/Protobuf); Debezium CDC | Redpanda, Pulsar |
| Policy | **OPA / Rego** (data and infrastructure policies), **Cedar** (application authorisation) | - |
| Authorisation | **OpenFGA** (Zanzibar-style relationship-based access) + OPA for ABAC | SpiceDB |
| Identity | Keycloak (self-hosted) or Auth0/Okta/Entra (SaaS); SCIM 2.0 | - |
| Storage | PostgreSQL, Neo4j / Neptune, OpenSearch, S3-compatible with Object Lock, ClickHouse | - |
| LLM | Provider-agnostic gateway (for example LiteLLM) routing to enterprise-approved models (for example Claude via Anthropic API, AWS Bedrock or Google Vertex); option for customer-hosted models | - |
| Infra | Kubernetes (EKS/AKS/GKE), Terraform, Helm, Argo CD (GitOps) | - |
| Observability | OpenTelemetry → Grafana stack (Tempo, Loki, Mimir) or Datadog | - |
| Security | Vault / cloud KMS, Trivy/Snyk, Sigstore cosign, OWASP ZAP | - |

## 6. Build approach per module

All modules follow the same pattern: **domain model → APIs → events → workflows → UI page → connectors → content → AI assist**.

| Module | Builds on shared services | Module-specific build items | Hardest problem and approach |
|--------|---------------------------|-----------------------------|-------------------------------|
| **Governance** | Inventory & Graph, Policy Engine, Workflow, Assessment | Discovery connectors, classification engine (regex + ML + LLM), lineage parsers (SQL, OpenLineage), AI registry, stage-gate configurator, model card templates | **Discovery at scale.** Incremental metadata crawls, CDC from catalogues, OpenLineage push; avoid reading row data except for sampled classification inside the customer's network (agent-based) |
| **Risk** | Inventory, Assessment, Issue, Workflow, Analytics | Scoring engine, appetite engine, KRI ingestion pipeline, MRM validation workflow, FAIR Monte Carlo (v3), threat libraries | **Live KRIs.** Streaming ingestion from ML monitoring into the analytics store, threshold rules, breach events; keep KRI definitions as content |
| **Compliance** | Control & Obligation, Evidence, Workflow, Policy Engine, Content | Applicability rules engine, CCM test runner, cross-walk content, SoA generator, regulatory change pipeline | **Content quality and mappings.** A dedicated content team, OSCAL pipelines, semantic matching (embeddings) suggesting mappings for human approval |
| **Audit** | Audit Log, Evidence, Issue, Workflow, Reporting | Universe scorer, RCM builder, workpaper engine with review sign-offs, AI audit sandbox, external portal | **Independence and integrity.** Separate audit-log service and keys, SoD enforcement, read-only cross-module views, hash-chain verification |
| **Privacy** | Inventory & Graph, Assessment, Workflow, Issue | RoPA builder, DSAR orchestrator, identity graph, consent store, breach clocks, AI erasure handlers | **DSAR across systems and AI.** Connector-based search/delete with per-system adapters; a "suppress → retrain queue → verify" pattern for models; RAG index deletion via vector store APIs |

### 6.1 Build order (dependency-driven)

```mermaid
flowchart LR
    F[Foundation<br/>tenancy, IAM, audit log,<br/>workflow, events] --> G[Governance core<br/>inventory, classification]
    G --> C[Compliance core<br/>UCF, evidence]
    G --> R[Risk core<br/>register, assessment]
    G --> P[Privacy core<br/>RoPA, DPIA]
    C --> A[Audit core<br/>universe, engagements]
    R --> A
    P --> A
    C --> X[Cross-module automation<br/>CCM, KRIs, reg-change]
    R --> X
    P --> X
```

Governance comes first because every other module links to its inventory. Audit comes last among the cores because it consumes risk, control and privacy data.

## 7. Connector framework

| Aspect | Approach |
|--------|----------|
| Patterns | **Pull** (scheduled API crawls), **Push** (webhooks, OpenLineage, SDK), **Stream** (Kafka topics from customer platforms), **Agent** (on-prem/VPC agent for private networks) |
| SDK | Python connector SDK: auth, pagination, rate limiting, incremental state, schema mapping to the canonical model, evidence emission |
| Credentials | Stored in Vault or customer KMS; least privilege, read-only by default; per-connector service identity |
| Priority connectors (MVP) | Snowflake, Databricks (Unity Catalog), BigQuery, AWS (S3, Glue, SageMaker, Config), Azure (ADLS, Purview, Azure ML, Policy), GCP (Vertex), MLflow, dbt, Airflow, OpenLineage, Okta/Entra, Workday, Jira/ServiceNow, GitHub, Slack/Teams, LLM gateways |
| Certification | Each connector has contract tests, a sample dataset, and published permission scopes |

## 8. AI inside the platform (governed AI assist)

| Feature | Module | Guardrail |
|---------|--------|-----------|
| Auto-classification of columns and documents | GOV / PRV | Confidence thresholds; low confidence goes to a steward for review |
| Model card and DPIA drafting from metadata | GOV / PRV | Draft only; a human approves |
| Obligation extraction from regulatory text | CMP | Citation required for every obligation; reviewer approves |
| Control ↔ obligation mapping suggestions | CMP | Suggestion with similarity score; human accepts |
| Risk suggestions from asset context | RSK | Suggestion only |
| Workpaper and finding drafting | AUD | Clearly marked AI-drafted; reviewer sign-off required |
| Natural-language search ("Which high-risk AI systems use customer PII in the EU?") | All | Answers carry links to source records; RBAC applied before retrieval |

**Controls on our own AI:** every AI feature is registered in Attestra's Governance module with a model card; prompts and responses are logged (with PII redaction) to the audit log; tenant data is never used for model training; tenants can turn features off or bring their own model endpoint. The platform targets **ISO/IEC 42001** certification for itself.

## 9. Security, tenancy and access

### 9.1 Multi-tenancy

| Deployment | Isolation |
|------------|-----------|
| SaaS multi-tenant (default) | Postgres row-level security by `tenant_id`, per-tenant encryption keys (envelope encryption), tenant-scoped Kafka topics or headers, per-tenant search indices |
| SaaS single-tenant (regulated) | Dedicated namespace or cluster and dedicated databases |
| Customer VPC / on-prem | Helm-based install; connector agents only; air-gapped option without external LLM |

Data residency: regional cells (EU, US, UK, IN, APAC); tenant data pinned to its region.

### 9.2 Authorisation model

- **RBAC** for coarse roles (Platform Admin, Module Admin, Owner, Steward, Analyst, Tester, Auditor, Viewer, External Auditor, Regulator).
- **ReBAC (OpenFGA)** for object-level access (for example "owner of asset X can edit risks linked to X").
- **ABAC** for attributes (business unit, legal entity, region, classification).
- **Segregation of Duties** rules, for example:
  - A user cannot approve a risk acceptance they requested.
  - 3rd-line Audit roles get read-only access to 1st- and 2nd-line records and cannot test controls they own.
  - A model developer cannot be the independent validator for the same model.
  - Audit log administration is separate from application administration.

### 9.3 Security controls

SSO (SAML/OIDC) + MFA; SCIM; TLS 1.3; AES-256 at rest with customer-managed keys (BYOK/HYOK); secrets in Vault/KMS; signed container images; SBOM per release; quarterly penetration tests; bug bounty; SOC 2 Type II, ISO 27001, ISO 27701 and ISO 42001 for the platform itself.

## 10. Non-functional requirements

| Category | Target |
|----------|--------|
| Availability | 99.9% (standard), 99.95% (enterprise tier) |
| RPO / RTO | RPO ≤ 15 min, RTO ≤ 4 h; multi-AZ, cross-region backups |
| Performance | P95 page load < 2 s; P95 API < 300 ms for reads; search < 1 s |
| Scale (per tenant) | 10M+ assets, 100M+ lineage edges, 50k controls, 1M evidence items, 10B audit log entries/year |
| Audit log integrity | 100% hash-chain verifiability; daily anchoring |
| Accessibility | WCAG 2.2 AA |
| Localisation | i18n-ready; RTL support; per-tenant date and number formats |
| Data retention | Configurable per object type; legal hold overrides |
| Observability | Distributed tracing on 100% of errors; SLO dashboards per module |

## 11. Delivery roadmap

| Phase | Duration (indicative) | Scope | Exit criteria |
|-------|----------------------|-------|---------------|
| **0. Foundation** | Months 0-3 | Tenancy, IAM/SSO, RBAC/SoD, audit log service, workflow engine, event bus, evidence service, content service, design system, platform shell with the five pages | Platform shell live; audit trail verifiable; CI/CD and IaC in place |
| **1. Governance + Compliance MVP** | Months 3-7 | GOV inventory, classification, ownership, policies, AI registry and gates; CMP frameworks (EU AI Act, ISO 42001, NIST AI RMF, ISO 27001, SOC 2, GDPR), UCF, manual testing, evidence, readiness | First design-partner customer runs an ISO 42001 gap assessment end to end |
| **2. Risk + Privacy MVP** | Months 6-10 | RSK register, AI and data risk assessments, MRM workflow, treatments, KRIs (manual/API), incidents; PRV RoPA, DPIA/AI-DPIA, DSAR workflow, breach clocks | AI use case flows intake → risk → DPIA → controls → gate approval |
| **3. Audit MVP + integration** | Months 9-12 | AUD universe, plan, engagements, RCM, workpapers, findings; cross-module events fully wired; board reporting | One internal audit of an AI system performed in the platform with 2nd-line reliance |
| **4. Automation (v2)** | Months 12-18 | CCM, compliance-as-code, telemetry KRIs, regulatory change, DSAR orchestration and AI erasure, AI audit toolkit, external portal, policy-as-code | ≥ 60% controls with automated evidence at design partners |
| **5. Intelligence (v3)** | Months 18-24+ | FAIR quantification, decision reconstruction, ABAC push-down, agent governance, predictive compliance | Enterprise GA across regulated industries |

Phases overlap on purpose; separate module teams can run in parallel once the foundation exists.

## 12. Team structure

| Team | Responsibility | Indicative size |
|------|---------------|-----------------|
| Platform / Foundation | Tenancy, IAM, workflow, events, evidence, audit log, infra | 6-8 |
| Governance squad | GOV module + discovery/classification/lineage | 6-8 |
| Risk squad | RSK module + KRIs + MRM | 5-6 |
| Compliance squad | CMP module + CCM | 5-6 |
| Audit squad | AUD module + audit log UI + portal | 4-5 |
| Privacy squad | PRV module + DSAR orchestration | 5-6 |
| Connectors team | Connector SDK + priority connectors | 4-6 |
| AI/ML team | AI assist, classification models, evaluation | 3-5 |
| Content & Regulatory team | Framework libraries, cross-walks, templates (GRC SMEs and lawyers) | 3-5 |
| Design / UX | Design system, page UX, research | 3-4 |
| QA / SRE / Security | Test automation, reliability, AppSec | 4-6 |
| Product management | One PM per module + platform PM | 6-7 |

Each squad owns its module end to end (domain, APIs, page, events). The platform team owns shared services and the **event contract registry**.

## 13. Engineering practices

| Practice | Approach |
|----------|----------|
| Domain-driven design | Five bounded contexts plus a shared kernel (Asset, Control, Evidence, Issue, Assessment) |
| Contracts | OpenAPI and AsyncAPI specs in a contract repository; consumer-driven contract tests (Pact) between modules |
| Testing | Unit → contract → integration (Testcontainers) → E2E (Playwright) → performance (k6) → security (SAST/DAST/SCA) |
| Content testing | Framework catalogues validated against OSCAL schema; mapping regression tests |
| Release | Trunk-based development, feature flags, canary deployments, GitOps |
| Docs | Architecture Decision Records (ADRs) for each significant choice; public API docs |
| Dogfooding | Attestra runs its own SOC 2 / ISO 27001 / ISO 42001 programme in Attestra |

## 14. Build risks and mitigations

| Risk | Mitigation |
|------|------------|
| Scope sprawl (five large products) | Strict MVP per module; shared services first; design-partner-driven backlog |
| Regulatory content goes stale | Dedicated content team; versioned content releases independent of code; partner content feeds |
| Connector maintenance burden | SDK + contract tests; prioritise by customer demand; community and partner connectors |
| Module coupling becomes tangled | Event-driven contracts, single ownership per entity, architecture fitness functions in CI |
| Performance of graph at scale | Graph sharding by tenant; precomputed impact views; incremental lineage |
| Trust in AI-assisted outputs | Human-in-the-loop by design, citations, confidence scores, AI features logged and governed |
| Competing with incumbents (OneTrust, Collibra, ServiceNow, Credo AI) | Differentiate on **unified data + AI** coverage, deep interdependency automation, open standards and connectors |
