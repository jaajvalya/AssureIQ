# 02 — Risk: Solution Coverage

> **Module code:** `RSK` · **Route:** `/risk` · **Owner persona:** Chief Risk Officer / Head of Model Risk / CISO
> **Related:** [Governance](01-governance-coverage.md) · [Compliance](03-compliance-coverage.md) · [Audit](04-audit-coverage.md) · [Privacy](05-privacy-coverage.md) · [Interdependencies](../integration/interdependencies.md)

---

## 1. Purpose and outcomes

The Risk module identifies, assesses, treats and monitors **data risk** and **AI risk**, and connects them to enterprise risk management (ERM). It takes risk management from yearly spreadsheets to **continuous, quantified and asset-linked** risk.

**Outcomes the business gets**
- One data and AI risk register, linked to the asset inventory and the controls.
- Consistent scoring (qualitative 5×5 and quantitative FAIR) against an approved risk appetite.
- Live KRIs from production telemetry such as drift, bias, incidents and quality.
- AI model risk management that meets regulator expectations (SR 11-7, EU AI Act Art. 9, PRA SS1/23).

## 2. Scope

| Risk domain | Examples |
|-------------|----------|
| **Data risk** | Data quality failure, data loss, unauthorised access, data leakage, retention breach, residency breach, lineage gaps in regulatory reports |
| **AI / model risk** | Model error, drift, bias and discrimination, lack of explainability, hallucination, prompt injection, jailbreak, data poisoning, model theft, over-reliance, agent overreach, IP/copyright infringement, toxic output |
| **Third-party AI risk** | Foundation model provider risk, AI SaaS vendors, open-source model licence and provenance |
| **Operational and resilience** | AI/data platform outages, concentration risk (DORA), key-person risk |
| **Conduct and reputational** | Unfair outcomes, customer harm, misleading AI-generated content |
| **Regulatory** | Non-compliance exposure, sent to **Compliance** |

## 3. Standards alignment

| Standard | How Risk supports it |
|----------|---------------------|
| ISO 31000:2018 | Process: context → identify → analyse → evaluate → treat → monitor → communicate |
| COSO ERM 2017 | Links to strategy, risk appetite, performance; reporting to the board |
| ISO/IEC 23894:2023 | AI-specific risk management guidance |
| NIST AI RMF 1.0 + AI 600-1 | **MAP**, **MEASURE**, **MANAGE** functions; the 12 GenAI risk categories |
| EU AI Act Art. 9 | Risk management system for high-risk AI across the lifecycle |
| SR 11-7 / OCC 2011-12 / PRA SS1/23 | Model inventory, tiering, independent validation, ongoing monitoring, effective challenge |
| FAIR (Open Group O-RA/O-RT) | Quantitative loss exposure (loss event frequency × magnitude) |
| MITRE ATLAS, OWASP Top 10 for LLM / Agentic AI | Threat taxonomy for AI systems |
| ISO/IEC 27005 | Information security risk for data assets |

## 4. Capability coverage

### 4.1 Risk framework configuration

| Capability | Description | Priority |
|------------|-------------|----------|
| Risk taxonomy | Hierarchical L1–L3 taxonomy (Data, AI/Model, Third-party, Operational…), mapped to the enterprise ERM taxonomy | MVP |
| Scoring methodology | Configurable likelihood × impact matrix (3×3 / 5×5), with impact dimensions: financial, regulatory, customer, reputational, safety | MVP |
| Risk appetite and tolerances | Board-approved appetite statements, with quantitative tolerances tied to KRIs | MVP |
| AI threat library | Preloaded from MITRE ATLAS, OWASP LLM/Agentic Top 10, NIST AI 600-1 | MVP |

### 4.2 Risk identification

| Capability | Description | Priority |
|------------|-------------|----------|
| Risk register | Risks linked to assets (from **Governance**), processes, vendors and controls | MVP |
| Risk templates | Pre-built risk scenarios for each asset type (for example, "LLM customer chatbot": hallucination, PII leakage, prompt injection) | MVP |
| Automated suggestions | Suggest risks from asset attributes: classification, tier, autonomy, data used | v2 |
| Emerging risk radar | Track new risks (new regulations, new attack techniques) | v2 |

### 4.3 Risk and control self-assessment (RCSA) and AI risk assessment

| Capability | Description | Priority |
|------------|-------------|----------|
| AI risk assessment | Structured assessment for each AI use case and model: purpose, impact on individuals, autonomy, explainability, robustness, fairness, security, third-party dependency | MVP |
| AI impact assessment | ISO/IEC 42005-aligned assessment of societal and individual impact; Fundamental Rights Impact Assessment (EU AI Act Art. 27) | v2 |
| RCSA campaigns | Scheduled assessments sent to 1st-line owners | MVP |
| Inherent → residual scoring | Residual score uses control effectiveness from **Compliance** and **Audit** test results | MVP |
| Data risk assessment | Assessment of each dataset or domain: sensitivity, exposure, quality, retention | MVP |

### 4.4 Model risk management (MRM)

| Capability | Description | Priority |
|------------|-------------|----------|
| Model tiering | Materiality × complexity × regulatory use gives Tier 1–4; drives validation depth and frequency | MVP |
| Independent validation | Validation workplan: conceptual soundness, data, outcome analysis, benchmarking, sensitivity analysis; findings tracked | MVP |
| GenAI / LLM validation | Red-teaming results, hallucination rate, groundedness, jailbreak success rate, toxicity, bias probes | v2 |
| Ongoing monitoring | Performance, stability (PSI/CSI), drift, fairness metrics pulled from monitoring tools | v2 |
| Model limitations and overlays | Recorded limitations, compensating controls, management overlays | v2 |
| Effective challenge log | Evidence of challenge from 2nd line to 1st line | v2 |

### 4.5 Risk quantification

| Capability | Description | Priority |
|------------|-------------|----------|
| Qualitative heatmaps | Inherent and residual heatmaps by domain or business unit | MVP |
| FAIR quantification | Monte Carlo simulation of annualised loss exposure (ALE) | v3 |
| Scenario analysis | Stress scenarios such as "foundation model provider outage 72h" or "bias regulatory action" | v3 |
| Aggregation | Roll up to business unit, legal entity and enterprise for ERM | v2 |

### 4.6 Risk treatment

| Capability | Description | Priority |
|------------|-------------|----------|
| Treatment options | Mitigate / Transfer / Avoid / Accept | MVP |
| Mitigation plans | Action plans with owners and due dates; link to new or existing controls in **Compliance** | MVP |
| Risk acceptance | Formal acceptance with approver set by score and appetite, plus an expiry date; also used for **Governance** policy exceptions | MVP |
| Escalation | Automatic escalation when residual risk exceeds appetite | MVP |

### 4.7 Key Risk Indicators (KRIs) and monitoring

| Capability | Description | Priority |
|------------|-------------|----------|
| KRI library | Pre-built data and AI KRIs (see §9) | MVP |
| Telemetry ingestion | Pull metrics from ML monitoring (Arize, Fiddler, Evidently, WhyLabs), data quality tools, SIEM, DLP, AI gateways | v2 |
| Thresholds and alerts | Green / Amber / Red thresholds tied to appetite; breaches create issues | MVP |
| Risk-trend analytics | Trend, velocity, and leading versus lagging indicators | v2 |

### 4.8 Third-party and AI vendor risk

| Capability | Description | Priority |
|------------|-------------|----------|
| Vendor inventory | Shared with **Governance** (vendors are assets) | MVP |
| AI vendor due diligence | Questionnaires covering training data provenance, model cards, security (SOC 2 / ISO 42001 certificates), data use for training, indemnities | MVP |
| Contract obligations | DPA, AI-specific clauses; sent to **Privacy** and **Compliance** | v2 |
| Fourth-party / concentration | Concentration on foundation model providers and cloud regions | v3 |

### 4.9 Incidents and loss events

| Capability | Description | Priority |
|------------|-------------|----------|
| AI incident register | Harm events, near-misses, model failures; aligned with OECD AI Incident reporting and EU AI Act Art. 73 serious incident reporting | MVP |
| Data incident register | Data quality incidents and data loss; personal-data breaches go to **Privacy** | MVP |
| Root cause and lessons learned | RCA templates; updates risk likelihood | v2 |
| Loss event data | Actual losses captured for calibration (Basel operational-risk style) | v3 |

## 5. Page design (`/risk`)

| Tab | Content |
|-----|---------|
| **Overview** | Heatmap (inherent and residual), top 10 risks, risks over appetite, KRI breaches, open treatments |
| **Register** | Filterable risk register; group by taxonomy, asset, business unit |
| **Assessments** | AI risk assessments, impact assessments, RCSA campaigns |
| **Model Risk** | Model inventory by tier, validation schedule, validation findings, monitoring dashboards |
| **KRIs** | KRI catalogue, live values, thresholds, breaches |
| **Treatments** | Action plans, acceptances (with expiry), escalations |
| **Vendors** | Third-party and AI vendor risk |
| **Incidents** | AI and data incident register |
| **Appetite** | Appetite statements and current position versus tolerance |

## 6. Core entities owned by Risk

| Entity | Key attributes |
|--------|----------------|
| `Risk` | id, title, taxonomy_path, description, cause, consequence, linked_assets[], owner, inherent_L/I, residual_L/I, appetite_status |
| `RiskAssessment` | type (AI / Data / RCSA / Impact), subject_urn, questionnaire_version, responses, score, approver |
| `ModelValidation` | model_version_urn, tier, scope, validator, findings[], outcome, next_due |
| `KRI` / `KRIValue` | metric, source, thresholds, value, timestamp, status |
| `Treatment` | type, actions[], linked_controls[], owner, due_date |
| `RiskAcceptance` | risk_id, justification, approver, expiry_date |
| `Incident` | type, severity, harm_category, affected_assets[], rca, regulatory_reportable |
| `Vendor` / `VendorAssessment` | criticality, AI_usage, certifications, score |
| `AppetiteStatement` | category, statement, tolerance metrics |

## 7. Key workflows

```mermaid
flowchart LR
    A[Asset registered / changed in GOV] --> B[Suggest risks from templates]
    B --> C[Assess inherent risk]
    C --> D[Map existing controls from CMP]
    D --> E[Control effectiveness from CMP tests / AUD]
    E --> F[Residual risk]
    F --> G{Within appetite?}
    G -->|Yes| H[Monitor via KRIs]
    G -->|No| I[Treatment plan]
    I --> J[New / enhanced controls → CMP]
    I --> K[Risk acceptance with expiry]
    H --> L{KRI breach?}
    L -->|Yes| M[Issue + reassess]
    M --> C
```

Other workflows: model validation cycle, AI incident triage → RCA → reassessment, vendor onboarding due diligence, risk acceptance renewal, quarterly risk reporting to the risk committee.

## 8. Roles and RACI

| Activity | CRO / Head of MRM | Risk Owner (1st line) | Risk Manager (2nd line) | Model Validator | AI Product Owner | Internal Audit |
|----------|------------------|----------------------|------------------------|-----------------|------------------|----------------|
| Set risk appetite | A/R | C | R | C | I | I |
| Identify and assess risk | I | A/R | C | C | R | I |
| Independent model validation | A | I | C | R | C | I |
| Approve risk acceptance (over threshold) | A | R | C | C | C | I |
| KRI monitoring | I | R | A | C | R | I |
| Assure the risk framework | I | I | I | I | I | A/R |

## 9. KPIs and KRIs

| Metric | Type | Example threshold |
|--------|------|-------------------|
| Risks above appetite | KRI | 0 unaccepted |
| Tier 1 models overdue for validation | KRI | 0 |
| Model drift (PSI) above threshold | KRI | PSI > 0.25 = Red |
| Fairness metric breaches (disparate impact ratio) | KRI | DIR < 0.8 = Red |
| LLM hallucination / ungrounded rate | KRI | > 2% = Amber, > 5% = Red |
| Prompt-injection / jailbreak attempts blocked vs. succeeded | KRI | Any success = Red |
| AI incidents (severity ≥ High) per quarter | KRI | trending down |
| Expired risk acceptances still active | KRI | 0 |
| Overdue treatment actions | KPI | < 10% |
| Assessment coverage of Tier 1–2 AI systems | KPI | 100% |

## 10. External integrations

ERM/GRC suites (ServiceNow IRM, Archer, MetricStream) for risk roll-up; ML monitoring (Arize, Fiddler, Evidently, WhyLabs, Databricks Lakehouse Monitoring); AI red-teaming and evaluation (Garak, PyRIT, promptfoo); AI gateways and guardrails (Lakera, NeMo Guardrails, Azure AI Content Safety); SIEM/SOAR (Splunk, Sentinel); TPRM (OneTrust, Prevalent, SecurityScorecard); threat intelligence feeds.

## 11. Interdependencies (summary)

| Direction | With | What flows |
|-----------|------|-----------|
| **← In** | Governance | Asset inventory, AI tier, lineage (blast radius), quality breaches, exception requests |
| **← In** | Compliance | Control effectiveness for residual scoring; regulatory non-compliance as risk |
| **← In** | Audit | Audit findings that raise likelihood; independent control test results |
| **← In** | Privacy | Privacy risks from DPIAs; personal-data breach events |
| **Out →** | Governance | Risk rating on assets; acceptance decisions for exceptions; gate input |
| **Out →** | Compliance | Treatment plans that need new controls; risk-based control prioritisation |
| **Out →** | Audit | Risk-based audit planning input (high residual risk → audit priority) |
| **Out →** | Privacy | AI risk results for DPIA; vendor risk for processor due diligence |

Full detail: [Interdependencies](../integration/interdependencies.md).

## 12. Release scope

| Release | Scope |
|---------|-------|
| **MVP** | Taxonomy, scoring, appetite, register, AI and data risk assessments, model tiering and validation workflow, treatments and acceptance, KRI library (manual and API), incident register, vendor due diligence |
| **v2** | Telemetry-driven KRIs, GenAI validation, ongoing monitoring, impact and FRIA assessments, aggregation, RCA |
| **v3** | FAIR quantification, scenario analysis, concentration risk, loss-data calibration |
