# 04 — Audit: Solution Coverage

> **Module code:** `AUD` · **Route:** `/audit` · **Owner persona:** Chief Audit Executive / Head of IT & AI Audit
> **Related:** [Governance](01-governance-coverage.md) · [Risk](02-risk-coverage.md) · [Compliance](03-compliance-coverage.md) · [Privacy](05-privacy-coverage.md) · [Interdependencies](../integration/interdependencies.md)

---

## 1. Purpose and outcomes

Audit provides **independent assurance** (the 3rd line) that data and AI governance, risk management and controls are designed well and work. It also provides the **platform-wide audit trail**: an immutable record of every material action in AssureIQ and in connected AI systems.

The module has two parts:
1. **Audit management.** Plan, execute and report on audits; manage findings. Used by Internal Audit and external auditors.
2. **Audit trail and AI logging.** Tamper-evident logs of platform actions plus AI decision and inference logs. Used by everyone and by regulators (EU AI Act Art. 12 and 19, record-keeping).

**Outcomes the business gets**
- A risk-based audit plan driven by live risk and control data, not last year's plan.
- Audits that **rely** on 2nd-line testing and evidence already in the platform, which cuts fieldwork effort.
- One findings lifecycle, through remediation and validation.
- Regulator-ready, tamper-evident audit trails for AI decisions.

## 2. Scope

| Dimension | Coverage |
|-----------|----------|
| Audit types | Internal audit, IT audit, AI/algorithmic audit, data governance audit, privacy audit, model validation review, vendor audit, external certification audit, regulatory examination, NYC LL144 bias audit |
| Auditable entities | Processes, data domains, AI systems, models, platforms, vendors, legal entities, controls |
| Trail coverage | Platform user actions, configuration changes, approvals, AI inference and decision logs, data access logs (federated) |

## 3. Standards alignment

| Standard | How Audit supports it |
|----------|----------------------|
| IIA Global Internal Audit Standards (2024) | Domains III–V: governing the function, managing it, performing engagements (planning, execution, communication, monitoring) |
| IIA Three Lines Model (2020) | Clear separation of 1st, 2nd and 3rd line roles and views |
| COSO Internal Control 2013 | 5 components and 17 principles as the audit evaluation criteria |
| COBIT 2019 | IT governance objectives (APO, BAI, DSS, MEA) |
| ISO 19011:2018 | Guidelines for auditing management systems (ISO 42001, 27001, 27701 internal audits) |
| ISO/IEC 42001 Cl. 9.2 | AIMS internal audit programme |
| ISAE 3000 / 3402, SSAE 18 | External assurance engagements (SOC reports) |
| IIA AI Auditing Framework, ISACA AI Audit Toolkit, ICO AI Auditing Framework | AI-specific audit programmes |
| EU AI Act Art. 12, 19, 26(6) | Automatic logging for high-risk AI, log retention (≥ 6 months) |

## 4. Capability coverage

### 4.1 Audit universe and risk-based planning

| Capability | Description | Priority |
|------------|-------------|----------|
| Audit universe | Auditable entities pulled from **Governance** inventory (assets, AI systems, domains, processes) and **Compliance** frameworks | MVP |
| Risk-based scoring | Audit priority = residual risk (from **Risk**) + control health (from **Compliance**) + time since last audit + regulatory focus + prior findings | MVP |
| Annual / rolling plan | Multi-year plan, resource capacity, board/Audit Committee approval | MVP |
| Dynamic re-planning | Events (major AI incident, KRI breach, new regulation) suggest plan changes | v2 |

### 4.2 Engagement management

| Capability | Description | Priority |
|------------|-------------|----------|
| Engagement planning | Scope, objectives, criteria, team, timeline, budget, independence declarations | MVP |
| Risk and control matrix (RCM) | Auto-built from linked risks (RSK) and controls (CMP) for the scoped entities | MVP |
| Audit programmes library | Pre-built programmes: AI governance (ISO 42001), model risk (SR 11-7), GenAI/LLM application audit, data governance (DCAM), privacy (GDPR/27701), data quality (BCBS 239), algorithmic bias audit | MVP |
| Fieldwork workpapers | Test steps, sampling, results, reviewer sign-off; version-controlled | MVP |
| Reliance on 2nd line | Reuse CMP test results and evidence, with a reliance assessment | MVP |
| PBC requests | Document requests to auditees (shared mechanism with CMP) | MVP |
| Time tracking | Hours by engagement and phase | v2 |
| Review notes | Multi-level review (senior → manager → CAE) | MVP |

### 4.3 AI / algorithmic audit toolkit

| Capability | Description | Priority |
|------------|-------------|----------|
| Model documentation review | Checklist against model card, Annex IV technical documentation, datasheets | MVP |
| Re-performance | Re-run evaluation suites (fairness, robustness, accuracy) against the registered model version in a sandbox | v2 |
| Bias audit | Disparate impact, equal opportunity, demographic parity per protected attribute; NYC LL144 impact ratio report | v2 |
| GenAI audit | Prompt and response log sampling, guardrail effectiveness, red-team result review | v2 |
| Explainability review | Global and local explanations (SHAP/LIME) sampled for decisions | v3 |
| Data provenance audit | Training data lineage and licence/consent verification via **Governance** lineage and **Privacy** consent | v2 |

### 4.4 Findings and issue management

| Capability | Description | Priority |
|------------|-------------|----------|
| Findings | Condition, criteria, cause, effect, recommendation (5 Cs); severity rating | MVP |
| Management action plans | Owner, due date, agreed actions | MVP |
| Follow-up and validation | Auditor validates closure with evidence; reopen if ineffective | MVP |
| Shared issue model | Findings, deficiencies (CMP), privacy issues (PRV) and risk issues (RSK) share one issue model with a `source` attribute | MVP |
| Ageing and escalation | Overdue escalation to the Audit Committee | MVP |

### 4.5 Reporting

| Capability | Description | Priority |
|------------|-------------|----------|
| Audit reports | Templated reports with opinion (Satisfactory / Needs Improvement / Unsatisfactory) | MVP |
| Audit Committee pack | Plan progress, key findings, overdue actions, thematic insights | MVP |
| Thematic analysis | Recurring root causes across audits | v2 |
| Quality Assurance and Improvement Program (QAIP) | Internal quality reviews of audit work, as the IIA requires | v2 |

### 4.6 Platform audit trail

| Capability | Description | Priority |
|------------|-------------|----------|
| Immutable activity log | Every create, update, delete, approve and export in AssureIQ: who, what, when, before/after values | MVP |
| Tamper evidence | Hash-chained (Merkle) log segments; periodic anchoring; WORM storage (S3 Object Lock / Azure immutable blob) | MVP |
| Approval provenance | Full chain of approvals for stage gates, risk acceptances, policy versions | MVP |
| Search and export | Search by object, user, time; export for regulators with integrity proof | MVP |
| SIEM forwarding | Stream to Splunk / Sentinel / Chronicle | MVP |

### 4.7 AI system logging (record-keeping)

| Capability | Description | Priority |
|------------|-------------|----------|
| Inference / decision logs | Federated index of AI inference logs (input reference, output, model version, confidence, human override) from AI gateways and model endpoints | v2 |
| Retention by tier | Log retention policy by AI risk tier and jurisdiction (EU AI Act ≥ 6 months for deployers) | v2 |
| Privacy-safe logging | Pseudonymise or redact personal data in logs per **Privacy** rules | v2 |
| Decision reconstruction | Rebuild an individual AI decision (model version + input + features + output + explanation) for contestation or complaints | v3 |

### 4.8 External auditor and regulator portal

| Capability | Description | Priority |
|------------|-------------|----------|
| Scoped access | Time-limited, read-only, scoped access for external auditors and regulators | v2 |
| Evidence packages | Pre-assembled packages per framework (SOC 2, ISO 42001, EU AI Act notified body) | v2 |
| Q&A tracking | Auditor queries and responses | v2 |

## 5. Page design (`/audit`)

| Tab | Content |
|-----|---------|
| **Overview** | Plan completion, open findings by severity and age, overdue actions, audit opinions trend |
| **Universe & Plan** | Audit universe with risk scores; annual and rolling plan; capacity |
| **Engagements** | List and detail: planning, RCM, workpapers, review notes, report |
| **Programmes** | Audit programme library (AI, data, privacy, MRM) |
| **Findings** | Findings register, action plans, validation |
| **Audit Trail** | Searchable immutable log with integrity verification |
| **AI Logs** | Federated AI inference and decision log explorer |
| **External Portal** | Auditor and regulator access management and packages |
| **Committee** | Audit Committee packs and minutes |

## 6. Core entities owned by Audit

| Entity | Key attributes |
|--------|----------------|
| `AuditableEntity` | ref_urn (asset / process / vendor / framework), risk_score, last_audit_date |
| `AuditPlan` | period, entities[], approved_by, status |
| `Engagement` | type, scope, objectives, criteria, team, dates, opinion |
| `Workpaper` | engagement_id, test_steps, samples, results, evidence[], preparer, reviewer |
| `Finding` (subtype of `Issue`) | condition, criteria, cause, effect, recommendation, severity, linked_controls[], linked_risks[], linked_assets[] |
| `ActionPlan` | finding_id, owner, due_date, status, validation_evidence |
| `AuditLogEntry` | actor, action, object_urn, before, after, ts, hash, prev_hash |
| `AIDecisionLog` (index) | system_urn, model_version, request_ref, output_ref, override, ts |

## 7. Key workflows

```mermaid
flowchart LR
    A[Universe from GOV + CMP] --> B[Risk score from RSK + CMP]
    B --> C[Annual plan → Audit Committee]
    C --> D[Engagement planning]
    D --> E[Auto-build RCM from RSK + CMP]
    E --> F[Fieldwork: rely on CMP tests / re-perform]
    F --> G[Findings]
    G --> H[Action plans]
    H --> I[Validation]
    G --> J[Control status → CMP<br/>Risk likelihood → RSK<br/>Policy gaps → GOV]
    I --> K[Close + report]
```

Other workflows: external certification audit (ISO 42001 stage 1 and 2), regulatory examination response, AI bias audit (LL144), audit trail integrity verification, QAIP review.

## 8. Roles and RACI

| Activity | CAE | Audit Manager | Auditor | Auditee / Control Owner | 2nd Line (Risk/Compliance) | Audit Committee |
|----------|-----|---------------|---------|------------------------|---------------------------|-----------------|
| Approve audit plan | R | C | I | I | C | A |
| Plan engagement | A | R | C | C | C | I |
| Perform fieldwork | I | A | R | C | C | – |
| Agree action plans | I | A | R | R | C | I |
| Validate remediation | I | A | R | C | I | I |
| Report to committee | R | C | I | I | I | A |

**Independence:** Audit users can read all modules but cannot edit 1st- or 2nd-line records, enforced by RBAC and segregation of duties (SoD) rules. See the [build approach](../approach/build-approach.md) for SoD.

## 9. KPIs and KRIs

| Metric | Type | Target |
|--------|------|--------|
| Audit plan completion | KPI | ≥ 90% |
| High-risk AI systems audited in cycle | KPI | 100% within 24 months |
| Reliance on 2nd-line testing (hours saved) | KPI | ≥ 30% |
| Findings overdue > 90 days | KRI | 0 high |
| Repeat findings | KRI | trending down |
| Audit trail integrity verification failures | KRI | 0 |
| AI systems in scope of logging without log coverage | KRI | 0 |

## 10. External integrations

Audit management suites (AuditBoard, TeamMate+, Workiva) for import/export; data analytics (ACL/Galvanize, Python notebooks) for full-population testing; SIEM; object storage with WORM; AI gateways and model endpoints for inference logs; e-signature for report sign-off.

## 11. Interdependencies (summary)

| Direction | With | What flows |
|-----------|------|-----------|
| **← In** | Governance | Audit universe; lifecycle gate evidence; policy versions; lineage for provenance audits |
| **← In** | Risk | Residual risk for planning; risk and control matrix; model validation reports |
| **← In** | Compliance | Control library, 2nd-line test results, evidence, readiness |
| **← In** | Privacy | RoPA, DPIAs, DSAR logs, breach records as audit subjects |
| **Out →** | Governance | Findings on policies and assets; governance maturity opinion |
| **Out →** | Risk | Findings raise risk likelihood; control failures |
| **Out →** | Compliance | 3rd-line test results change control status; external audit outcomes |
| **Out →** | Privacy | Privacy audit findings; log redaction requirements loop |
| **Out → All** | Platform | Immutable audit trail of every module's actions |

Full detail: [Interdependencies](../integration/interdependencies.md).

## 12. Release scope

| Release | Scope |
|---------|-------|
| **MVP** | Universe and risk-based plan, engagements, RCM auto-build, programmes library, workpapers, findings and action plans, reports, platform immutable audit trail with SIEM forwarding |
| **v2** | AI audit toolkit (re-performance, bias, GenAI), AI inference log federation, external auditor and regulator portal, dynamic re-planning, QAIP, thematic analysis |
| **v3** | Decision reconstruction, continuous auditing analytics, LLM-assisted workpaper drafting with reviewer controls |
