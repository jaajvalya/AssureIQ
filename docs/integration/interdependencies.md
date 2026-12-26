# Interdependencies - How the Five Solutions Connect

> **Related:** [Platform README](../README.md) · [Build Approach](../approach/build-approach.md)
> **Coverage:** [Governance](../coverage/01-governance-coverage.md) · [Risk](../coverage/02-risk-coverage.md) · [Compliance](../coverage/03-compliance-coverage.md) · [Audit](../coverage/04-audit-coverage.md) · [Privacy](../coverage/05-privacy-coverage.md)

---

## 1. Why they must be connected

Governance, Risk, Compliance, Audit and Privacy are five views of **the same objects**:

- A **dataset** (Governance) holds **personal data** (Privacy), carries **risks** (Risk), is protected by **controls** that satisfy **regulations** (Compliance), and is **audited** (Audit).
- An **AI model** cannot go live until Governance gates pass, and those gates depend on a risk assessment (Risk), a DPIA (Privacy) and mapped controls (Compliance). Every approval is recorded in the trail (Audit).

If the modules are separate, the same information is entered several times, statuses contradict each other, and nobody can answer "are we compliant right now?". Attestra connects them through:

1. **One shared object model** with a single owner for each entity (§2-3).
2. **A dependency contract** between modules (§4).
3. **Domain events** that propagate change (§5).
4. **End-to-end workflows** that cross modules (§6).
5. **Propagation and integrity rules** (§7-8).
6. **Shared UI patterns** (§9).

## 2. Shared object model

```mermaid
erDiagram
    ASSET ||--o{ LINEAGE_EDGE : "flows to"
    ASSET ||--o{ RISK : "exposed to"
    ASSET ||--o{ CONTROL : "in scope of"
    ASSET ||--o{ PROCESSING_ACTIVITY : "used in"
    ASSET }o--o{ POLICY : "governed by"
    ASSET ||--o{ ISSUE : "has"
    ASSET ||--o{ AI_DECISION_LOG : "emits"

    AI_USE_CASE ||--o{ MODEL_VERSION : "implemented by"
    AI_USE_CASE ||--o{ ASSESSMENT : "assessed by"
    MODEL_VERSION ||--o{ ASSET : "trained on (dataset)"

    POLICY ||--o{ POLICY_STATEMENT : contains
    POLICY_STATEMENT }o--o{ CONTROL : "implemented by"

    OBLIGATION }o--o{ CONTROL : "satisfied by"
    FRAMEWORK ||--o{ OBLIGATION : contains

    RISK }o--o{ CONTROL : "mitigated by"
    RISK ||--o{ TREATMENT : "treated by"
    RISK ||--o{ RISK_ACCEPTANCE : "accepted via"
    RISK ||--o{ KRI : "monitored by"

    CONTROL ||--o{ CONTROL_TEST : "tested by"
    CONTROL_TEST }o--o{ EVIDENCE : uses
    WORKPAPER }o--o{ EVIDENCE : uses

    PROCESSING_ACTIVITY ||--o{ ASSESSMENT : "DPIA"
    PROCESSING_ACTIVITY }o--|| PURPOSE : "for"
    ASSESSMENT ||--o{ RISK : "raises"

    ENGAGEMENT ||--o{ WORKPAPER : contains
    ENGAGEMENT ||--o{ ISSUE : "raises (finding)"
    ISSUE }o--o{ CONTROL : "relates to"
    ISSUE }o--o{ RISK : "relates to"

    INCIDENT }o--o{ ASSET : affects
    INCIDENT ||--o| BREACH : "may be"
    VENDOR ||--o{ ASSET : provides
```

`ASSET` is a supertype for DataAsset, AIUseCase, AIModel, Dataset, Prompt/Agent, Platform, Process and Vendor.

## 3. Entity ownership matrix

**Rule:** only the owner module can change an entity's core fields. Other modules **read** it and **link** to it.

| Entity | Owner | Governance | Risk | Compliance | Audit | Privacy |
|--------|-------|-----------|------|-----------|-------|---------|
| Asset / AI Use Case / Model | **GOV** | Owns | Read, link risks | Read, scope controls | Read (universe) | Read, link RoPA, set purpose tags* |
| Classification tags | **GOV** | Owns | Read | Read (applicability) | Read | Read; PII tags confirmed by PRV |
| Lineage | **GOV** | Owns | Read (blast radius) | Read | Read (provenance) | Read (data map) |
| Policy / Statement | **GOV** | Owns | Read | Link to controls | Read, raise findings | Read |
| Risk / Treatment / Acceptance / KRI | **RSK** | Show on asset | Owns | Link controls | Read, raise findings | Create privacy risks (via event) |
| Incident | **RSK** | Show on asset | Owns | Read | Read | Owns `Breach` subtype |
| Framework / Obligation / Control | **CMP** | Link statements | Link risks | Owns | Read, test (3rd line) | Read privacy obligations |
| Control Test (2nd line) | **CMP** | Show status | Read effectiveness | Owns | Rely / re-perform | Read |
| Evidence | **Shared service** | Contribute | Contribute | Contribute | Contribute | Contribute |
| Engagement / Workpaper / Finding | **AUD** | Read findings | Read findings | Read findings | Owns | Read findings |
| Audit Log | **AUD** (service) | Write-only | Write-only | Write-only | Owns (read/verify) | Write-only |
| Processing Activity / DPIA / DSAR / Consent / Breach | **PRV** | Show on asset | Read DPIA risks | Read as evidence | Read | Owns |
| Issue (common model) | **Shared service**, subtype owner = source module | GOV issues | Risk issues | Deficiencies | Findings | Privacy issues |
| Vendor | **GOV** (inventory) | Owns record | Owns vendor risk assessment | Contract obligations | Vendor audits | Owns DPA / processor data |

\* Privacy writes `purpose` and `lawful_basis` tags to assets through the Governance tagging API, so Governance stays the single store for tags.

## 4. Dependency matrix

Read as **row → column: what the row module provides to the column module**.

| Provides ↓ to → | Governance | Risk | Compliance | Audit | Privacy |
|-----------------|-----------|------|-----------|-------|---------|
| **Governance** | - | Asset inventory, AI risk tier, lineage for blast radius, data quality breaches, policy exception requests | Policy statements to map, asset scope for controls, attestation evidence, gate evidence | Audit universe, stage-gate approval history, policy versions, lineage for provenance testing | PII/SPI/PHI classification, lineage for data maps, AI models and RAG indexes that use personal data, retention policy |
| **Risk** | Risk rating on asset, risk acceptance for exceptions, risk-assessment outcome as a gate input | - | Treatments that need new or improved controls, risk-based test prioritisation | Residual risk for audit planning, RCM risks, model validation reports | AI risk results for DPIA, vendor risk for processors, incident register |
| **Compliance** | Control status on asset, new obligations needing policies | Control effectiveness for residual risk, non-compliance exposure as risk | - | Control library, 2nd-line test results, evidence for reliance, external auditor package | Privacy obligations and applicability, regulatory change affecting privacy |
| **Audit** | Findings on assets and policies, governance maturity opinion | Findings that raise likelihood, independent control test failures | 3rd-line test results that change control status, external audit outcomes | - | Privacy audit findings, AI decision logs for Art. 22 explanations |
| **Privacy** | Purpose and lawful-basis tags, retention rules, DPIA outcome as a gate input | Privacy risks from DPIAs, breach events as incidents | RoPA and DSAR/breach SLA metrics as evidence, privacy control status | RoPA, DPIAs, DSAR and breach records as audit subjects; log redaction rules | - |

### 4.1 Dependency graph

```mermaid
flowchart LR
    GOV((Governance))
    RSK((Risk))
    CMP((Compliance))
    AUD((Audit))
    PRV((Privacy))

    GOV -- assets, tiering, lineage --> RSK
    GOV -- policies, scope --> CMP
    GOV -- universe, gate history --> AUD
    GOV -- PII classification, lineage --> PRV

    RSK -- risk ratings, acceptances --> GOV
    RSK -- treatments → controls --> CMP
    RSK -- residual risk → plan --> AUD
    RSK -- AI risk → DPIA --> PRV

    CMP -- control status --> GOV
    CMP -- effectiveness --> RSK
    CMP -- tests, evidence --> AUD
    CMP -- privacy obligations --> PRV

    AUD -- findings --> GOV
    AUD -- findings → likelihood --> RSK
    AUD -- 3rd-line results --> CMP
    AUD -- decision logs --> PRV

    PRV -- purpose, retention, DPIA gate --> GOV
    PRV -- privacy risks, breaches --> RSK
    PRV -- RoPA, SLA evidence --> CMP
    PRV -- privacy records --> AUD
```

## 5. Event catalogue

Events are published to Kafka using the transactional outbox pattern (see [Build Approach §4.3](../approach/build-approach.md#43-change-data-capture)). Naming: `<module>.<entity>.<past-tense-verb>`.

### 5.1 Governance events

| Event | Consumers | Effect |
|-------|-----------|--------|
| `gov.asset.registered` | RSK, CMP, AUD, PRV | RSK suggests risk templates; CMP evaluates control scope and applicability; AUD adds to universe; PRV checks for personal data |
| `gov.asset.classified` | PRV, CMP, RSK | PII tag → PRV adds asset to data map and checks RoPA coverage; CMP re-runs applicability (for example HIPAA); RSK re-scores sensitivity |
| `gov.aiusecase.submitted` | RSK, PRV, CMP | RSK starts AI risk assessment; PRV starts threshold DPIA; CMP runs EU AI Act classification and obligation mapping |
| `gov.aiusecase.tiered` | RSK, CMP, AUD | RSK sets validation depth; CMP attaches high-risk obligations; AUD raises audit priority |
| `gov.modelversion.changed` | RSK, PRV, CMP | Re-validation if material; DPIA review if training data changed; control re-test |
| `gov.gate.approved` / `gov.gate.rejected` | AUD, RSK, CMP | Recorded in trail; KRIs start; evidence for gate control |
| `gov.policy.published` | CMP, AUD | CMP maps statements to controls; AUD notes policy version |
| `gov.exception.requested` | RSK | Creates a risk acceptance request |
| `gov.quality.breached` | RSK | KRI update; incident if severe |
| `gov.owner.left` | All | Reassignment tasks for all owned objects |

### 5.2 Risk events

| Event | Consumers | Effect |
|-------|-----------|--------|
| `rsk.risk.assessed` | GOV, AUD | Risk badge on asset; audit universe score updated |
| `rsk.assessment.completed` | GOV | Gate prerequisite satisfied (or blocked) |
| `rsk.risk.overappetite` | GOV, CMP, AUD | Escalation; CMP prioritises tests; AUD considers ad-hoc review |
| `rsk.treatment.created` | CMP | Creates control design task |
| `rsk.acceptance.approved` / `.expired` | GOV, CMP | Exception granted or revoked; compliance waiver status |
| `rsk.kri.breached` | GOV, AUD, PRV | Asset health flag; dynamic audit re-planning; PRV alerted if privacy KRI |
| `rsk.incident.created` | PRV, CMP, AUD | PRV breach assessment if personal data; CMP checks related controls; AUD logs |
| `rsk.validation.completed` | GOV, AUD | Gate input; audit evidence |

### 5.3 Compliance events

| Event | Consumers | Effect |
|-------|-----------|--------|
| `cmp.obligation.added` / `.changed` | GOV, RSK, PRV, AUD | Impact analysis: policy update tasks (GOV), regulatory risk (RSK), RoPA/DPIA review (PRV), audit programme update (AUD) |
| `cmp.control.mapped` | GOV, RSK | Control shown on assets and risks |
| `cmp.control.tested` | RSK, AUD, GOV | Residual risk recalculated; reliance available; asset control status |
| `cmp.control.failed` | RSK, GOV, AUD, PRV | Residual risk up; asset flagged; audit attention; privacy notified if privacy control |
| `cmp.evidence.expired` | GOV, AUD | Owner task; reliance invalidated |
| `cmp.deficiency.raised` | RSK, AUD | Risk issue link; audit tracking |
| `cmp.framework.readiness.changed` | Reporting | Board dashboard |

### 5.4 Audit events

| Event | Consumers | Effect |
|-------|-----------|--------|
| `aud.engagement.started` | GOV, RSK, CMP, PRV | Notify owners in scope; PBC requests |
| `aud.finding.raised` | GOV, RSK, CMP, PRV | Finding badge on asset/policy; likelihood adjustment; control status set to "Ineffective (3rd line)"; privacy issue if relevant |
| `aud.finding.closed` | RSK, CMP | Status restored after validation |
| `aud.log.integrity.failed` | All admins, SIEM | Security incident |

### 5.5 Privacy events

| Event | Consumers | Effect |
|-------|-----------|--------|
| `prv.processing.recorded` | GOV, CMP | Purpose and lawful-basis tags on assets; RoPA evidence |
| `prv.dpia.completed` | GOV, RSK, CMP | Gate prerequisite; privacy risks created; mitigations become controls |
| `prv.dpia.priorconsultation.required` | GOV, CMP | Gate blocked; regulatory submission tracked |
| `prv.dsar.received` / `.closed` | GOV, AUD, CMP | Lineage lookup; trail; SLA metric as evidence |
| `prv.erasure.ai.required` | GOV, RSK | Model flagged for retrain or unlearning; RAG suppression task; risk if not feasible |
| `prv.consent.withdrawn` | GOV | Consent tag updated; downstream pipelines filter the record |
| `prv.breach.declared` | RSK, CMP, AUD | Incident linked; notification control evidence; audit trail |
| `prv.retention.exceeded` | GOV, RSK | Deletion task; KRI |

### 5.6 Event envelope (standard)

```json
{
  "event_id": "01J9Z3K8V6N2Q4T7X0B5C1D3E9",
  "event_type": "gov.asset.classified",
  "event_version": "1.2",
  "tenant_id": "t_acme",
  "occurred_at": "2026-11-28T10:15:30Z",
  "actor": { "type": "user|service", "id": "u_123" },
  "subject_urn": "urn:pramaan:t_acme:dataset:snowflake.sales.customers",
  "correlation_id": "wf_ai_onboarding_8842",
  "payload": {
    "added_tags": ["PII", "EU_RESIDENT"],
    "removed_tags": [],
    "classification": "Confidential"
  },
  "audit_hash": "sha256:…"
}
```

## 6. End-to-end cross-module workflows

### 6.1 Onboarding a new AI system (the main cross-module flow)

```mermaid
sequenceDiagram
    autonumber
    actor PO as AI Product Owner
    participant GOV as Governance
    participant RSK as Risk
    participant PRV as Privacy
    participant CMP as Compliance
    participant AUD as Audit (trail)
    participant ARB as AI Review Board

    PO->>GOV: Submit AI use-case intake
    GOV->>GOV: Auto-tier (EU AI Act + internal tier)
    GOV-->>RSK: gov.aiusecase.submitted
    GOV-->>PRV: gov.aiusecase.submitted
    GOV-->>CMP: gov.aiusecase.submitted
    RSK->>RSK: AI risk assessment (reuses intake answers)
    PRV->>PRV: Threshold check → AI-DPIA (reuses RSK answers)
    PRV-->>RSK: prv.dpia.completed (privacy risks)
    CMP->>CMP: Applicability → obligations → map UCF controls
    RSK-->>CMP: rsk.treatment.created (new controls)
    CMP->>CMP: Test control design
    RSK->>RSK: Independent validation (Tier 1-2)
    RSK-->>GOV: rsk.assessment.completed + rsk.validation.completed
    PRV-->>GOV: prv.dpia.completed (approved)
    CMP-->>GOV: cmp.control.tested (design effective)
    GOV->>ARB: Gate pack (model card, risk, DPIA, controls)
    ARB->>GOV: Approve
    GOV-->>AUD: gov.gate.approved (immutable record)
    GOV-->>RSK: Start KRIs (drift, bias, hallucination)
    Note over AUD: Use case enters audit universe with risk-based priority
```

**Gate rule:** `Deploy` gate opens only when all of these are true:
- `RiskAssessment.status = Approved` and residual risk is within appetite, or an approved `RiskAcceptance` exists.
- `PrivacyAssessment.outcome ∈ {Approved, NotRequired}` and no prior consultation is pending.
- All **key** controls mapped to the use case have `design_effective = true`.
- `ModelValidation.outcome = Pass` (Tier 1-2) and the model card is complete.

### 6.2 Regulatory change ripple

```mermaid
flowchart LR
    A[CMP: new / amended regulation] --> B[CMP: obligations parsed + applicability]
    B --> C[GOV: policies needing update]
    B --> D[CMP: control gaps → new controls]
    B --> E[PRV: RoPA / DPIA review for affected processing]
    B --> F[RSK: regulatory risk created/updated]
    D --> G[RSK: residual risk recalculated]
    C & D & E --> H[AUD: audit programme updated, plan re-prioritised]
```

### 6.3 Production AI incident or KRI breach

```mermaid
sequenceDiagram
    autonumber
    participant MON as ML Monitoring
    participant RSK as Risk
    participant GOV as Governance
    participant PRV as Privacy
    participant CMP as Compliance
    participant AUD as Audit

    MON->>RSK: Fairness metric DIR = 0.72 (threshold 0.8)
    RSK->>RSK: rsk.kri.breached → Incident (High)
    RSK-->>GOV: Asset health = Red; optional auto-suspend via gateway policy
    RSK-->>CMP: Check related controls (bias monitoring control)
    CMP->>CMP: Control marked Ineffective → cmp.control.failed
    CMP-->>RSK: Residual risk ↑ (over appetite → escalation)
    RSK-->>PRV: If personal-data harm / Art. 22 impact → assess
    RSK-->>AUD: Logged; AUD considers ad-hoc engagement
    RSK->>RSK: RCA → treatment → model change
    GOV->>GOV: gov.modelversion.changed → re-gate (§6.1 light path)
```

### 6.4 DSAR with AI erasure

```mermaid
flowchart LR
    A[PRV: DSAR erasure received] --> B[GOV: lineage → all assets holding subject data]
    B --> C[PRV: system deletion tasks]
    B --> D{Subject data in training set / RAG index?}
    D -->|RAG| E[GOV: delete from vector index]
    D -->|Training| F[GOV: flag model; retrain queue / unlearning]
    F --> G[RSK: risk if erasure not feasible in SLA; record rationale]
    C & E & F --> H[PRV: respond within SLA]
    H --> I[CMP: SLA metric = evidence for DSAR control]
    H --> J[AUD: full trail]
```

### 6.5 Annual audit cycle

```mermaid
flowchart LR
    A[GOV inventory + CMP frameworks] --> B[AUD universe]
    C[RSK residual risk] --> D[AUD risk scoring]
    E[CMP control health] --> D
    F[Prior AUD findings] --> D
    B --> D --> G[Audit plan → Committee]
    G --> H[Engagement: RCM auto-built from RSK + CMP]
    H --> I[Rely on CMP tests + evidence]
    I --> J[Findings]
    J --> K[CMP control status · RSK likelihood · GOV policy tasks · PRV issues]
```

### 6.6 Personal data breach

```mermaid
flowchart LR
    A[SIEM / DLP / AI output leak] --> B[RSK: incident]
    B --> C{Personal data?}
    C -->|Yes| D[PRV: breach declared → 72h clock]
    D --> E[GOV: lineage → affected assets & subjects]
    D --> F[PRV: risk-of-harm → notify DPA / individuals]
    B --> G[CMP: failed controls → deficiencies]
    G --> H[RSK: residual risk update]
    F & G --> I[AUD: trail + post-incident review]
```

## 7. Status propagation rules

These rules make sure a change in one module updates the others consistently.

| # | Rule | Formula / logic |
|---|------|-----------------|
| R1 | **Residual risk** | `residual = inherent × (1 − Σ weighted control_effectiveness)`, capped by control coverage; control effectiveness = latest of {CMP 2nd-line test, AUD 3rd-line test}, and 3rd-line "Ineffective" overrides |
| R2 | **Control status** | `Effective` only if the latest test passed **and** evidence is fresh **and** there are no open findings or deficiencies against the control |
| R3 | **Asset health** (shown on GOV asset page) | Worst of: risk RAG (RSK), control status (CMP), open high findings (AUD), privacy compliance (PRV: RoPA + lawful basis + DPIA), quality score (GOV) |
| R4 | **Framework readiness** | % of applicable requirements whose mapped controls are all `Effective`, excluding approved waivers (which link to RSK acceptances) |
| R5 | **Audit priority** | `w1·residual_risk + w2·(1−control_health) + w3·months_since_audit + w4·regulatory_flag + w5·open_findings` (weights configurable) |
| R6 | **Gate readiness** | See §6.1 gate rule |
| R7 | **Exception validity** | A GOV policy exception or CMP waiver is valid only while its linked RSK acceptance is approved and not expired |
| R8 | **Privacy compliance of asset** | Personal-data asset is compliant only if mapped to ≥ 1 processing activity with a lawful basis, within retention, and covered by a DPIA where required |

## 8. Integrity and consistency rules

| Rule | Enforcement |
|------|-------------|
| No orphan records: every Risk, Control scope, ProcessingActivity, Finding and Incident links to ≥ 1 asset URN (or an explicit enterprise-level scope) | API validation + nightly integrity job |
| Single writer per entity (see §3) | Authorisation policy + module boundary tests |
| Deleting or retiring an asset needs an impact check (linked risks, controls, RoPA, findings) and moves links to `retired` instead of deleting | Workflow guard |
| Cross-module references use URNs, never internal IDs | Schema lint |
| Events are versioned; consumers tolerate unknown fields; breaking changes need a new major version | Schema Registry compatibility = BACKWARD |
| Every state change that affects another module emits an event in the same DB transaction (outbox) | Architecture fitness test |
| Every mutating action writes an audit log entry | Middleware; CI check |
| Answers reused across assessments keep their provenance (who, when, which assessment) | Assessment engine |

## 9. Shared UI patterns

| Pattern | Description |
|---------|-------------|
| **Asset 360** | The asset page in Governance shows tabs from every module: Risks (RSK), Controls & Frameworks (CMP), Privacy (PRV), Findings & Trail (AUD). Each tab is a module-owned micro-frontend. |
| **Linked-object side panel** | From any object (risk, control, finding, DPIA) open linked objects in a side panel without leaving the page. |
| **Unified search** | One search bar over all modules (OpenSearch), filtered by RBAC. |
| **My Work inbox** | One task inbox across modules: attestations, assessments, PBC requests, DSAR tasks, remediation actions, approvals. |
| **Unified issue view** | Findings, deficiencies, privacy issues, risk issues and quality incidents in one list, filterable by source. |
| **Graph explorer** | Visual traversal: Regulation → Obligation → Control → Risk → Asset → Processing Activity → Finding. |
| **Executive cockpit** | Board view combining readiness (CMP), risk over appetite (RSK), privacy SLAs (PRV), audit opinion (AUD), inventory and AI gate status (GOV). |

## 10. Cross-module traceability (example)

One query from the graph explorer, answered from five modules:

> *"Show every high-risk AI system processing EU personal data, with open audit findings, where a mapped EU AI Act control is failing."*

```text
MATCH (u:AIUseCase {eu_ai_act_category:'HIGH'})
      -[:USES]->(d:Dataset)-[:TAGGED]->(:Tag {code:'PII'}),
      (d)-[:USED_IN]->(p:ProcessingActivity {jurisdiction:'EU'}),
      (u)-[:IN_SCOPE_OF]->(c:Control)-[:SATISFIES]->(:Obligation)<-[:CONTAINS]-(:Framework {code:'EU_AI_ACT'}),
      (c)<-[:RELATES_TO]-(f:Finding {status:'Open'})
WHERE c.status = 'Ineffective'
RETURN u, d, p, c, f
```

| Hop | Module providing the data |
|-----|---------------------------|
| AI use case, tier, dataset, PII tag | Governance |
| Processing activity, jurisdiction | Privacy |
| Control, obligation, framework, status | Compliance |
| Open finding | Audit |
| Residual risk shown in results | Risk |

## 11. Interdependency implementation checklist

- [ ] Canonical object model and URN scheme published (shared kernel)
- [ ] Entity ownership rules encoded in the authorisation policy
- [ ] Event catalogue in AsyncAPI, registered in Schema Registry
- [ ] Outbox + CDC pipeline per module
- [ ] Consumer handlers for every event in §5, with idempotency keys
- [ ] Propagation rules R1-R8 implemented as tested domain services
- [ ] Gate rule (§6.1) implemented in the workflow engine
- [ ] Asset 360 micro-frontend tabs for each module
- [ ] Cross-module E2E tests for flows 6.1-6.6
- [ ] Nightly integrity job (§8) with dashboard
