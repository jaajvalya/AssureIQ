# 01 — Governance: Solution Coverage

> **Module code:** `GOV` · **Route:** `/governance` · **Owner persona:** Chief Data Officer / Head of AI Governance
> **Related:** [Risk](02-risk-coverage.md) · [Compliance](03-compliance-coverage.md) · [Audit](04-audit-coverage.md) · [Privacy](05-privacy-coverage.md) · [Interdependencies](../integration/interdependencies.md)

---

## 1. Purpose and outcomes

Governance is the **system of record** for the platform. It answers four questions for every data and AI asset:

1. **What is it?** Inventory, classification, lineage.
2. **Who is accountable?** Owner, steward, custodian, AI product owner.
3. **What rules apply?** Policies, standards, data contracts, AI use policies.
4. **Is it fit for purpose?** Quality, documentation, lifecycle stage, approval status.

**Outcomes the business gets**
- One inventory of data and AI assets, covering at least 95% of production assets.
- Clear accountability for each critical asset (an owner and a steward).
- Policies written once and enforced through policy-as-code.
- An AI lifecycle with gates, so no model reaches production without approval.

## 2. Scope

| Dimension | Data | AI |
|-----------|------|----|
| Assets | Databases, tables, files, streams, APIs, reports, data products, glossary terms | Use cases, models (ML, LLM, foundation, fine-tuned), prompts, agents, datasets used for training/evaluation, AI vendors |
| Lifecycle | Create → ingest → store → use → share → archive → delete | Ideate → design → data prep → build → validate → deploy → monitor → retire |
| Controls | Classification, ownership, quality, retention, access | Intended-use limits, human oversight, model documentation, change control, evaluation thresholds |

## 3. Standards alignment

| Standard | How Governance supports it |
|----------|---------------------------|
| DAMA-DMBOK 2 | Covers the knowledge areas for governance, metadata, data quality, data architecture and reference/master data |
| EDM Council DCAM v2 / CDMC | Capability scoring; CDMC's 14 key controls (ownership, classification, lineage, catalogue, entitlements and others) |
| ISO/IEC 38505-1 | Board-level governance of data: evaluate, direct, monitor |
| ISO/IEC 42001:2023 | AI management system: AI policy (5.2), roles (5.3), AI system inventory, lifecycle (Annex A.6), data for AI (A.7) |
| NIST AI RMF 1.0 | **GOVERN** function (GV-1 to GV-6) and **MAP** function (context, categorisation) |
| EU AI Act | AI system inventory, risk classification (prohibited / high / limited / minimal), GPAI obligations, technical documentation (Annex IV) |
| ISO 8000 / ISO/IEC 25012 / ISO/IEC 5259 | Data quality dimensions and data quality for AI/ML |
| BCBS 239 | Critical data elements, lineage, data aggregation accuracy (banking) |

## 4. Capability coverage

### 4.1 Data and AI asset inventory (catalogue)

| Capability | Description | Priority |
|------------|-------------|----------|
| Automated discovery | Scan data platforms (Snowflake, Databricks, BigQuery, Redshift, S3/ADLS/GCS, Postgres, Kafka) and ML platforms (MLflow, SageMaker, Vertex AI, Azure ML, Hugging Face, LLM gateways) | MVP |
| Unified asset registry | One registry for data assets, AI models, AI use cases, prompts/agents, datasets and vendors, each with a stable URN | MVP |
| Business glossary | Terms, definitions, synonyms, hierarchies, linked to physical assets | MVP |
| Critical Data Elements (CDE) | Flag CDEs and link them to reports and regulatory submissions | v2 |
| Data products and contracts | Data product registry with schema, SLA, quality and usage contracts (ODCS-compatible) | v2 |
| Shadow AI detection | Find unregistered AI use from network/egress logs, SaaS discovery, API keys and code repositories | v2 |
| AI Bill of Materials (AI-BOM) | Components of each AI system: base model, adapters, datasets, libraries, licences (CycloneDX ML-BOM / SPDX 3.0 AI) | v2 |

### 4.2 Classification and tagging

| Capability | Description | Priority |
|------------|-------------|----------|
| Sensitivity classification | Public / Internal / Confidential / Restricted; automatic classification through pattern, ML and LLM classifiers | MVP |
| Personal data detection | PII, SPI and PHI detection at column level, sent to **Privacy** | MVP |
| Regulatory tags | GDPR, HIPAA, PCI, export control (ITAR/EAR), data residency | MVP |
| AI risk tier | EU AI Act category plus internal tier (Tier 1–4) from an intake questionnaire, sent to **Risk** | MVP |
| Tag propagation | Tags flow downstream through lineage | v2 |

### 4.3 Lineage

| Capability | Description | Priority |
|------------|-------------|----------|
| Technical lineage | Table and column level from SQL parsing, dbt, Spark, Airflow; OpenLineage ingestion | MVP |
| AI lineage | Dataset → feature → training run → model version → endpoint → application | MVP |
| Business lineage | Process-level view for non-technical users | v2 |
| Impact analysis | "What breaks if this changes?" across data and AI | v2 |

### 4.4 Ownership and stewardship

| Capability | Description | Priority |
|------------|-------------|----------|
| Accountability model | Owner, steward, custodian, AI product owner and model validator per asset; synced from HRIS | MVP |
| Domain model | Data domains and sub-domains (data mesh), with a governance council for each domain | MVP |
| Stewardship workbench | Task queue for stewards: certify, classify, resolve quality issues, review access | MVP |
| Orphan handling | Reassign assets automatically when an owner leaves (HRIS leaver event) | v2 |

### 4.5 Policy and standards management

| Capability | Description | Priority |
|------------|-------------|----------|
| Policy library | Data policy, AI acceptable-use policy, retention policy, quality standard, model risk policy; versioned with approval workflow | MVP |
| Policy-as-code | Rules written in OPA/Rego or Cedar and enforced at catalogue, query engine and AI gateway | v2 |
| Attestation | Owners attest to policies on a schedule | MVP |
| Exception management | Time-limited policy exceptions, each with risk acceptance (created in **Risk**) | MVP |
| Policy → control mapping | Each policy statement maps to controls in the Unified Control Framework (shared with **Compliance**) | MVP |

### 4.6 Data quality

| Capability | Description | Priority |
|------------|-------------|----------|
| Rules and monitors | Completeness, validity, accuracy, consistency, timeliness, uniqueness (ISO 25012); integrations with Great Expectations, Soda, dbt tests, Monte Carlo | MVP |
| Quality scorecards | By asset, domain and CDE | MVP |
| AI data quality | Representativeness, label quality, bias in training data, drift in feature distributions (ISO/IEC 5259) | v2 |
| Quality incidents | Breaches of thresholds create issues; repeated breaches feed **Risk** KRIs | MVP |

### 4.7 AI lifecycle governance

| Capability | Description | Priority |
|------------|-------------|----------|
| AI use-case intake | Questionnaire covering purpose, users, decisions affected, data used, autonomy level and vendor | MVP |
| Stage gates | Gates for Ideation → Design → Build → Validate → Deploy → Monitor → Retire, each with required artefacts | MVP |
| Model cards and system cards | Templated documentation; EU AI Act Annex IV technical documentation pack | MVP |
| Datasheets for datasets | Origin, collection method, consent basis, known limitations | v2 |
| Evaluation registry | Evaluation results (accuracy, robustness, fairness, toxicity, hallucination, jailbreak resistance), pulled from MLflow, W&B, promptfoo and similar tools | v2 |
| Human oversight design | Records the human-in-the-loop / on-the-loop / out-of-the-loop decision and its justification | MVP |
| Model change control | Retraining, prompt changes and model swaps trigger re-review based on materiality | v2 |
| Decommissioning | Retirement checklist, archive artefacts, revoke endpoints | v2 |

### 4.8 Access governance (data entitlements)

| Capability | Description | Priority |
|------------|-------------|----------|
| Access request workflow | Purpose-based access requests, with owner approval | v2 |
| Entitlement visibility | Who can access what, pulled from IAM, Snowflake/Databricks grants and Unity Catalog | v2 |
| Access reviews | Periodic certifications; results become evidence for **Compliance** and **Audit** | v2 |
| ABAC enforcement | Tag-based masking and row filters pushed to platforms | v3 |

### 4.9 Governance operating model

| Capability | Description | Priority |
|------------|-------------|----------|
| Councils and committees | Data Governance Council, AI Ethics/Review Board: agendas, decisions, minutes | MVP |
| Maturity assessment | DCAM / DMBOK / ISO 42001 maturity self-assessment with trend over time | v2 |
| RACI library | Standard RACI for each process | MVP |

## 5. Page design (`/governance`)

| Tab | Content |
|-----|---------|
| **Overview** | KPIs: inventory coverage, % owned, % classified, quality score, AI systems by stage and risk tier |
| **Catalogue** | Search across data and AI assets; filters by domain, classification, owner, tier |
| **Asset detail** | Tabs: Overview · Schema · Lineage · Quality · Policies · Risks (from RSK) · Controls (from CMP) · Privacy (from PRV) · Findings (from AUD) · History |
| **AI Registry** | Use cases and models, stage-gate board (Kanban), model cards |
| **Policies** | Library, versions, attestations, exceptions |
| **Quality** | Scorecards, rules, incidents |
| **Lineage** | Interactive graph explorer |
| **Stewardship** | My tasks, domain queues |
| **Operating Model** | Councils, decisions, RACI, maturity |

## 6. Core entities owned by Governance

| Entity | Key attributes |
|--------|----------------|
| `Asset` (supertype) | urn, type, name, domain, owner, steward, classification, lifecycle_state, source_system |
| `DataAsset` | schema, CDE flag, quality_score, retention_class, residency |
| `AIUseCase` | purpose, business_owner, affected_population, autonomy_level, eu_ai_act_category, internal_tier |
| `AIModel` / `ModelVersion` | framework, base_model, training_datasets[], eval_results[], deployment_targets[], model_card |
| `Policy` / `PolicyStatement` | version, effective_date, approver, mapped_controls[] |
| `GlossaryTerm`, `Domain`, `DataProduct`, `DataContract` | standard catalogue fields |
| `QualityRule` / `QualityResult` | dimension, threshold, status |
| `LineageEdge` | from_urn, to_urn, transform, run_id |

## 7. Key workflows

```mermaid
flowchart LR
    A[AI use-case intake] --> B{Auto-tiering}
    B -->|Prohibited| X[Reject + log]
    B -->|High / Tier 1-2| C[Risk assessment in RSK]
    B -->|Limited / Minimal| D[Light review]
    C --> E[Privacy DPIA in PRV if personal data]
    E --> F[Control mapping in CMP]
    D --> F
    F --> G[Validation and evaluations]
    G --> H{AI Review Board gate}
    H -->|Approve| I[Deploy + monitor]
    H -->|Reject / changes| G
    I --> J[Continuous monitoring → KRIs in RSK]
```

Other workflows: policy authoring and approval, policy attestation, exception request, data certification, quality incident triage, owner reassignment, model change re-review.

## 8. Roles and RACI

| Activity | CDO / Head of AI Gov | Data Owner | Data Steward | AI Product Owner | Model Validator (2nd line) | Internal Audit (3rd line) |
|----------|---------------------|-----------|-------------|-----------------|---------------------------|--------------------------|
| Approve data/AI policy | A | C | C | C | C | I |
| Classify asset | I | A | R | – | – | I |
| AI use-case intake | I | C | – | A/R | C | I |
| Stage-gate approval (Tier 1–2) | A | C | – | R | R | I |
| Quality rule definition | I | A | R | C | – | – |
| Independent review of governance | I | I | I | I | I | A/R |

## 9. KPIs and KRIs

| Metric | Type | Target |
|--------|------|--------|
| Inventory coverage (registered / discovered) | KPI | ≥ 95% |
| Critical assets with owner and steward | KPI | 100% |
| Assets classified | KPI | ≥ 98% |
| CDE quality score | KPI | ≥ 97% |
| AI systems in production without approved gate | KRI | 0 |
| Shadow AI instances detected (unregistered) | KRI | trending down |
| Overdue policy attestations | KRI | < 5% |
| Active expired policy exceptions | KRI | 0 |

## 10. External integrations

Data catalogues (Collibra, Alation, Atlan, Unity Catalog, DataHub, Purview) for two-way sync; lineage (OpenLineage, Marquez, dbt); quality (Great Expectations, Soda, Monte Carlo); ML platforms (MLflow, SageMaker, Vertex, Azure ML, Databricks); LLM gateways (LiteLLM, Kong AI, Azure APIM); HRIS (Workday, SuccessFactors); IAM (Okta, Entra ID); ITSM (ServiceNow, Jira).

## 11. Interdependencies (summary)

| Direction | With | What flows |
|-----------|------|-----------|
| **Out →** | Risk | Assets, AI tiering, quality breaches, lineage for impact analysis, policy exceptions |
| **Out →** | Compliance | Policy → control mappings, asset scope for controls, attestation evidence |
| **Out →** | Audit | Audit universe (assets, processes), lifecycle gate evidence, change history |
| **Out →** | Privacy | Personal data classification, lineage for data maps, AI models using personal data |
| **← In** | Risk | Risk ratings shown on assets; risk acceptance for exceptions |
| **← In** | Compliance | Control status shown on assets; new obligations that need new policies |
| **← In** | Audit | Findings tied to assets and policies; policy-gap findings |
| **← In** | Privacy | Lawful basis, retention, purpose limits applied to assets; DPIA result as a gate input |

Full detail: [Interdependencies](../integration/interdependencies.md).

## 12. Release scope

| Release | Scope |
|---------|-------|
| **MVP** | Inventory (data + AI), classification, ownership, policy library and attestation, basic lineage, AI intake and stage gates, model cards, quality scorecards |
| **v2** | Policy-as-code, AI-BOM, shadow AI, data contracts, AI data quality, evaluation registry, access reviews, maturity assessment |
| **v3** | ABAC enforcement push-down, autonomous agent governance (tool permissions, action limits), self-service data marketplace governance |
