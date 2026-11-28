# 03 — Compliance: Solution Coverage

> **Module code:** `CMP` · **Route:** `/compliance` · **Owner persona:** Chief Compliance Officer / CISO / Head of AI Compliance
> **Related:** [Governance](01-governance-coverage.md) · [Risk](02-risk-coverage.md) · [Audit](04-audit-coverage.md) · [Privacy](05-privacy-coverage.md) · [Interdependencies](../integration/interdependencies.md)

---

## 1. Purpose and outcomes

Compliance turns external **obligations** (laws, regulations, standards, contracts) into internal **controls**, then proves those controls work, **continuously and with evidence**. Its core is a **Unified Control Framework (UCF)**: each control is tested once and the result counts for many frameworks.

**Outcomes the business gets**
- One control library mapped to every applicable framework, so controls are not duplicated.
- Continuous control monitoring (CCM) through automated evidence collection.
- Real-time readiness for each framework (ISO 42001, EU AI Act, SOC 2, GDPR and others).
- Regulatory change management, so a new rule flows to impacted controls, policies and assets.

## 2. Scope

| Dimension | Coverage |
|-----------|----------|
| Obligation sources | Laws and regulations, industry standards, certifications, contractual obligations, internal policies (from **Governance**) |
| Control types | Preventive, detective, corrective; manual, IT-dependent manual, automated |
| Subject | Data assets, AI systems, processes, vendors, platforms, business units, legal entities |
| Jurisdictions | Multi-jurisdiction applicability engine (EU, UK, US federal/state, India, APAC, LATAM) |

## 3. Framework content library (preloaded)

| Category | Frameworks |
|----------|-----------|
| **AI-specific** | EU AI Act (Reg. 2024/1689) with timelines (prohibitions Feb 2025, GPAI Aug 2025, high-risk Aug 2026/2027), ISO/IEC 42001:2023 Annex A, NIST AI RMF 1.0 + AI 600-1, Colorado AI Act (SB 24-205), NYC Local Law 144 (AEDT bias audits), Singapore Model AI Governance Framework, Canada AIDA (draft), China Interim Measures for Generative AI, Korea AI Basic Act |
| **Data and privacy** (shared with **Privacy**) | GDPR, UK GDPR, CCPA/CPRA and US state laws, DPDP Act 2023, LGPD, PIPL, HIPAA, GLBA, COPPA |
| **Security** | ISO/IEC 27001:2022 Annex A, ISO/IEC 27017/27018, SOC 2 TSC, NIST CSF 2.0, NIST SP 800-53 r5, CIS Controls v8, CSA CCM v4 |
| **Sector** | PCI DSS v4.0, BCBS 239, SR 11-7, DORA, NIS2, FDA AI/ML SaMD guidance, MAS FEAT, RBI/SEBI guidelines, APRA CPS 230/234 |
| **Data management** | DCAM / CDMC key controls, ISO 8000 |

Content is kept as versioned, machine-readable catalogues (**NIST OSCAL** JSON) so that updates merge cleanly.

## 4. Capability coverage

### 4.1 Obligations library and applicability

| Capability | Description | Priority |
|------------|-------------|----------|
| Obligation register | Regulation → article → requirement → obligation, with citations | MVP |
| Applicability engine | Rules decide which obligations apply to which entity, asset, AI system or jurisdiction (for example, an AI system with EU users in the employment domain is EU AI Act high-risk, Annex III §4) | MVP |
| Scoping | Framework scope per business unit, legal entity, system | MVP |
| Contract obligations | Customer and vendor contractual obligations (from DPAs, MSAs) | v2 |

### 4.2 Unified Control Framework (UCF)

| Capability | Description | Priority |
|------------|-------------|----------|
| Common control library | Harmonised controls (for example `AI-GOV-01 AI system inventory maintained`) mapped many-to-many to obligations across frameworks | MVP |
| Cross-walks | Pre-built mappings (ISO 42001 ↔ NIST AI RMF ↔ EU AI Act; ISO 27001 ↔ SOC 2 ↔ NIST CSF) | MVP |
| Control design | Objective, owner, frequency, type, nature, key/non-key, linked policy statement (from **Governance**), linked risks (from **Risk**) | MVP |
| Control inheritance | Platform-level controls inherited by assets (for example, encryption at rest on Snowflake applies to all tables in it) | v2 |
| Control rationalisation | Find duplicate or overlapping controls | v2 |

### 4.3 Control testing and continuous control monitoring (CCM)

| Capability | Description | Priority |
|------------|-------------|----------|
| Test plans | Test of design (ToD) and test of operating effectiveness (ToE) with sampling methodology | MVP |
| Manual testing | Tester workbench, sample selection, test steps, conclusion | MVP |
| Automated evidence collection | Connectors pull configuration, logs and reports from cloud (AWS/Azure/GCP), data platforms, IAM, ML platforms, code repositories and ticketing | MVP |
| Continuous tests | Scheduled checks written as code (for example "all production models have an approved model card", "no public S3 buckets with Restricted data", "LLM gateway logging enabled") | v2 |
| Control health score | Effective / Partially effective / Ineffective / Not tested, rolled up by framework | MVP |
| Compliance-as-code | Rules in OPA/Rego, Cloud Custodian, Checkov; results stored as evidence | v2 |

### 4.4 Evidence management

| Capability | Description | Priority |
|------------|-------------|----------|
| Evidence repository | Shared platform Evidence Store: immutable (WORM), SHA-256 hashed, timestamped, with retention policy | MVP |
| Evidence requests (PBC) | Request evidence from control owners with due dates and reminders | MVP |
| Reuse | One evidence item satisfies many controls and frameworks ("test once, comply many") | MVP |
| Freshness | Evidence expiry and re-collection schedule | MVP |

### 4.5 Regulatory change management

| Capability | Description | Priority |
|------------|-------------|----------|
| Regulatory feed | Ingest regulatory updates (vendor feeds, official journals, RSS); an LLM-assisted summary of each change | v2 |
| Impact analysis | New or changed obligation → affected controls, policies (GOV), risks (RSK), processing activities (PRV), assets | v2 |
| Change tasks | Workflow to update controls and policies, with deadlines tied to effective dates | v2 |
| Horizon scanning | Pipeline of upcoming regulations with readiness status | v2 |

### 4.6 Framework readiness and certification

| Capability | Description | Priority |
|------------|-------------|----------|
| Readiness dashboards | % compliant per framework and requirement; gap list | MVP |
| Gap assessment | Guided self-assessment against a new framework | MVP |
| Statement of Applicability | Auto-generated ISO 27001 / ISO 42001 SoA | MVP |
| EU AI Act conformity | High-risk obligations tracker (Art. 8–15, 17, 26, 27, 43, 47–49, 72, 73); technical documentation pack (Annex IV); EU declaration of conformity; EU database registration | v2 |
| GPAI obligations | Transparency, copyright policy, training-content summary, systemic-risk duties (Art. 53–55) | v2 |
| Certification audit support | External auditor portal (via **Audit**) | v2 |

### 4.7 Issues, gaps and remediation

| Capability | Description | Priority |
|------------|-------------|----------|
| Control deficiencies | Classified as deficiency, significant deficiency or material weakness (SOX-style) | MVP |
| Remediation plans | Owners, milestones, validation of fix | MVP |
| Compliance exceptions | Waivers linked to **Risk** acceptance | MVP |

### 4.8 Regulatory reporting and transparency

| Capability | Description | Priority |
|------------|-------------|----------|
| Transparency notices | AI interaction disclosures, deepfake labelling (EU AI Act Art. 50) tracking | v2 |
| Regulatory submissions | Track filings, registrations, regulator correspondence | v2 |
| Bias audit reports | NYC LL144 annual bias audit tracking and publication | v2 |

## 5. Page design (`/compliance`)

| Tab | Content |
|-----|---------|
| **Overview** | Readiness by framework (gauges), control health, failing automated tests, upcoming regulatory deadlines |
| **Frameworks** | Each framework → requirements → mapped controls → status → evidence |
| **Controls** | UCF library; control detail with tests, evidence, risks, policies, assets |
| **Testing** | Test plans, test runs, CCM results, tester workbench |
| **Evidence** | Repository, requests (PBC), freshness |
| **Regulatory Change** | Feed, impact analyses, change tasks, horizon |
| **AI Act Hub** | AI systems by EU AI Act category, obligations per role (provider / deployer / importer / distributor), conformity status |
| **Issues** | Deficiencies, remediation, exceptions |

## 6. Core entities owned by Compliance

| Entity | Key attributes |
|--------|----------------|
| `Framework` / `FrameworkVersion` | name, issuer, version, effective_date, OSCAL catalogue |
| `Requirement` / `Obligation` | citation, text, applicability_rules, jurisdiction |
| `Control` | id, objective, type, nature, frequency, owner, key_control, automation_level, mapped_obligations[], mapped_policy_statements[], mapped_risks[], scope_assets[] |
| `ControlTest` / `TestRun` | test_type (ToD/ToE/automated), sample, result, tester, evidence[] |
| `Evidence` (shared) | hash, source, collected_at, expires_at, linked_controls[] |
| `RegulatoryChange` | source, summary, effective_date, impacted_objects[] |
| `Deficiency` | severity, control_id, root_cause, remediation_plan |

## 7. Key workflows

```mermaid
flowchart LR
    R[New regulation / version] --> A[Parse into obligations]
    A --> B[Applicability engine<br/>uses GOV inventory + PRV RoPA]
    B --> C[Map to existing UCF controls]
    C -->|Gap| D[Design new control<br/>+ policy update in GOV]
    C -->|Covered| E[Reuse evidence]
    D --> F[Test design]
    E --> G[Test operating effectiveness / CCM]
    F --> G
    G -->|Fail| H[Deficiency → remediation<br/>+ residual risk update in RSK]
    G -->|Pass| I[Readiness ↑ + evidence → AUD]
```

Other workflows: quarterly control self-certification, PBC evidence request cycle, SoA generation, EU AI Act conformity assessment for a high-risk system, external certification audit preparation.

## 8. Roles and RACI

| Activity | CCO / Head of Compliance | Compliance Analyst | Control Owner (1st line) | Control Tester (2nd line) | Legal | Internal Audit |
|----------|------------------------|--------------------|-------------------------|---------------------------|-------|----------------|
| Interpret regulation | A | R | I | I | R | I |
| Design and map control | A | R | C | C | C | I |
| Operate control and provide evidence | I | I | A/R | I | – | I |
| Test control (2nd line) | A | C | C | R | – | I |
| Remediate deficiency | I | C | A/R | C | – | I |
| Independent assurance | I | I | I | I | I | A/R |

## 9. KPIs and KRIs

| Metric | Type | Target |
|--------|------|--------|
| Framework readiness (% requirements met) | KPI | ≥ 95% for certified frameworks |
| Controls with automated evidence | KPI | ≥ 60% (year 1), ≥ 80% (year 2) |
| Key controls tested in cycle | KPI | 100% |
| Failing automated control tests open > 7 days | KRI | 0 |
| Evidence past expiry | KRI | < 2% |
| Open significant deficiencies / material weaknesses | KRI | 0 |
| Regulatory changes not assessed within SLA (30 days) | KRI | 0 |
| High-risk AI systems without conformity assessment before go-live | KRI | 0 |

## 10. External integrations

Cloud posture (AWS Config / Security Hub, Azure Policy / Defender, GCP SCC); IaC scanning (Checkov, OPA); IAM (Okta, Entra ID); code (GitHub, GitLab); ticketing (Jira, ServiceNow); regulatory content providers; GRC suites (ServiceNow, Archer, AuditBoard, Vanta, Drata) for import/export; OSCAL tooling.

## 11. Interdependencies (summary)

| Direction | With | What flows |
|-----------|------|-----------|
| **← In** | Governance | Policy statements to map; asset inventory for scoping and applicability; attestation evidence |
| **← In** | Risk | Treatment plans needing controls; risk-based prioritisation of testing |
| **← In** | Audit | 3rd-line test results and findings that change control status |
| **← In** | Privacy | Privacy obligations; RoPA for applicability; DSAR and breach SLA performance as evidence |
| **Out →** | Governance | Control status on assets; obligations needing new or changed policies |
| **Out →** | Risk | Control effectiveness for residual risk; non-compliance exposure as risk |
| **Out →** | Audit | Control library, test results and evidence for reliance; external auditor package |
| **Out →** | Privacy | Privacy-control health; regulatory change affecting privacy |

Full detail: [Interdependencies](../integration/interdependencies.md).

## 12. Release scope

| Release | Scope |
|---------|-------|
| **MVP** | Obligations library (EU AI Act, ISO 42001, NIST AI RMF, GDPR, ISO 27001, SOC 2), UCF with cross-walks, applicability, manual testing, evidence store and PBC, readiness dashboards, SoA, deficiencies |
| **v2** | Automated evidence and CCM, compliance-as-code, regulatory change management, EU AI Act conformity and GPAI module, control inheritance, transparency tracking |
| **v3** | LLM-assisted obligation extraction from any regulation, predictive compliance (forecasting test failures), regulator-facing portal |
