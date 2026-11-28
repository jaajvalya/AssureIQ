# 05 — Privacy: Solution Coverage

> **Module code:** `PRV` · **Route:** `/privacy` · **Owner persona:** Data Protection Officer (DPO) / Chief Privacy Officer
> **Related:** [Governance](01-governance-coverage.md) · [Risk](02-risk-coverage.md) · [Compliance](03-compliance-coverage.md) · [Audit](04-audit-coverage.md) · [Interdependencies](../integration/interdependencies.md)

---

## 1. Purpose and outcomes

Privacy makes sure personal data, in analytics, operations and **AI training and inference**, is processed lawfully, fairly, transparently and only as far as needed. It puts **privacy by design and by default** (GDPR Art. 25) into the data and AI lifecycle.

**Outcomes the business gets**
- An accurate Record of Processing Activities (RoPA), generated from the actual data estate rather than surveys alone.
- A DPIA or PIA for every high-risk processing activity and every AI system that uses personal data, before go-live.
- Data subject rights (DSAR) fulfilled within the legal deadline, including deletion from AI training sets where needed.
- Consent and purpose enforced at the point of data use.
- Breaches assessed and notified within 72 hours (GDPR) or the local deadline.

## 2. Scope

| Dimension | Coverage |
|-----------|----------|
| Data categories | Personal data, special categories (Art. 9), children's data, criminal data, PHI, financial PII, biometric, location, inferred and derived data (including model outputs about individuals) |
| Processing contexts | Operational systems, analytics, data sharing, cross-border transfers, AI training, fine-tuning, RAG retrieval, inference, automated decision-making (Art. 22) |
| Roles | Controller, joint controller, processor, sub-processor |
| Jurisdictions | GDPR/UK GDPR, CCPA/CPRA and US state laws (VA, CO, CT, TX and others), DPDP Act 2023 (India), LGPD, PIPL, PIPEDA, APPI, PDPA (SG), POPIA |

## 3. Standards alignment

| Standard | How Privacy supports it |
|----------|------------------------|
| GDPR | Art. 5 principles, 6/9 lawful basis, 12–22 rights, 25 by design, 28 processors, 30 RoPA, 32 security, 33–34 breach, 35 DPIA, 44–49 transfers |
| ISO/IEC 27701:2019/2025 | Privacy Information Management System (PIMS): controller and processor controls |
| ISO/IEC 29100 / 29134 | Privacy framework; PIA guidelines |
| NIST Privacy Framework 1.0 | Identify-P, Govern-P, Control-P, Communicate-P, Protect-P |
| EDPB guidelines | DPIA criteria, Opinion 28/2024 on AI models and personal data, legitimate-interest assessment |
| EU AI Act Art. 10, 26(9), 27 | Data governance for training data, DPIA reuse for deployers, FRIA |
| ISO/IEC 27018 | PII protection in public cloud |
| IAB TCF 2.2, Global Privacy Control | Consent signalling |
| ISO/IEC 20889 | De-identification techniques |

## 4. Capability coverage

### 4.1 Data discovery and data mapping

| Capability | Description | Priority |
|------------|-------------|----------|
| Personal data discovery | Uses **Governance** classification (PII/SPI/PHI) at column, file and document level, including unstructured data and vector stores | MVP |
| Data map | Systems → processing activities → data categories → data subjects → recipients → transfers, built from GOV lineage | MVP |
| Data subject index | Locate an individual's data across systems for DSAR (identity graph) | v2 |
| AI data map | Which models were trained or fine-tuned on personal data; which RAG indexes contain personal data | MVP |

### 4.2 Record of Processing Activities (RoPA)

| Capability | Description | Priority |
|------------|-------------|----------|
| RoPA register | Art. 30 fields for controller and processor: purposes, categories, recipients, transfers, retention, security measures | MVP |
| Auto-population | Pre-fill from data map, asset inventory and vendor inventory; owners confirm | MVP |
| Purpose registry | Controlled list of purposes; each asset and AI use case is bound to permitted purposes | MVP |
| Lawful basis | Lawful basis per purpose (consent, contract, legal obligation, vital interest, public task, legitimate interest) with LIA records | MVP |

### 4.3 Privacy impact assessments

| Capability | Description | Priority |
|------------|-------------|----------|
| Threshold assessment | Screening questions (EDPB nine criteria) decide whether a DPIA is required | MVP |
| DPIA / PIA | Full Art. 35 DPIA: necessity, proportionality, risks to rights and freedoms, mitigations; DPO opinion; prior consultation trigger (Art. 36) | MVP |
| AI-specific DPIA | Extra sections: training data lawfulness, memorisation and extraction risk, inference about individuals, Art. 22 automated decisions, explainability, rights handling in models | MVP |
| LIA / TIA | Legitimate interest assessment; transfer impact assessment (Schrems II) | v2 |
| Combined assessments | One assessment that meets DPIA + AI risk assessment (RSK) + FRIA, so teams answer each question once | v2 |
| Privacy risks to Risk | DPIA residual risks are pushed to the **Risk** register | MVP |

### 4.4 Consent and preference management

| Capability | Description | Priority |
|------------|-------------|----------|
| Consent records | Who, what purpose, when, how, version of notice, withdrawal | v2 |
| Preference centre | End-user preference UI and APIs | v3 |
| Consent enforcement | Consent and purpose tags pushed to data platforms and AI pipelines; training jobs exclude records without permitted purpose | v2 |
| Signal handling | GPC, TCF strings, Do-Not-Sell/Share | v3 |

### 4.5 Data subject rights (DSAR)

| Capability | Description | Priority |
|------------|-------------|----------|
| Intake | Web form, email, API; identity verification | MVP |
| Workflow | Access, rectification, erasure, restriction, portability, objection, opt-out of sale/sharing, rights related to automated decisions | MVP |
| System orchestration | Automated search and delete/export across connected systems; manual tasks for others | v2 |
| AI rights handling | Erasure and objection for AI: remove from training sets, queue for retraining or machine unlearning, suppress in RAG indexes, output filters | v2 |
| SLA tracking | Statutory deadlines (GDPR 1 month + extension, CCPA 45 days, DPDP and others) | MVP |
| Explanation of AI decisions | Meaningful information about logic involved (Art. 15(1)(h), Art. 22), using **Audit** decision reconstruction | v3 |

### 4.6 Retention and minimisation

| Capability | Description | Priority |
|------------|-------------|----------|
| Retention schedule | Retention rules per data category, purpose and jurisdiction (shared with **Governance** retention policy) | MVP |
| Retention enforcement | Detect over-retained data; deletion workflows; legal hold | v2 |
| Minimisation checks | Flag unused personal columns in AI features and training sets | v2 |
| Privacy-enhancing technologies (PETs) | Track use of pseudonymisation, anonymisation, differential privacy, synthetic data, federated learning, confidential computing; record re-identification risk | v2 |

### 4.7 Third parties and transfers

| Capability | Description | Priority |
|------------|-------------|----------|
| Processor register | Processors and sub-processors with DPAs (shared vendor inventory with **Governance** and **Risk**) | MVP |
| AI vendor privacy review | Does the provider train on customer data? Data residency, retention, zero-data-retention options | MVP |
| Cross-border transfers | Transfer mechanism (adequacy, SCCs, BCRs, DPF), TIA, data residency map | v2 |

### 4.8 Breach and incident management

| Capability | Description | Priority |
|------------|-------------|----------|
| Breach register | Personal data breaches: nature, categories, approximate numbers, consequences, measures | MVP |
| Risk-of-harm assessment | Decide whether notification to the regulator or individuals is needed, by jurisdiction | MVP |
| Notification clock | 72-hour GDPR timer and other jurisdictional timers, with templates | MVP |
| AI privacy incidents | Training data extraction, PII leakage via LLM output, model inversion | MVP |
| Link to Risk incidents | Shared incident model with **Risk** | MVP |

### 4.9 Notices and transparency

| Capability | Description | Priority |
|------------|-------------|----------|
| Privacy notice management | Versioned notices per product and jurisdiction, linked to RoPA purposes | v2 |
| AI transparency | Notices for automated decision-making and AI interactions (shared tracking with **Compliance**) | v2 |

## 5. Page design (`/privacy`)

| Tab | Content |
|-----|---------|
| **Overview** | RoPA completeness, DPIAs pending, open DSARs vs SLA, breaches (open, clock), AI systems using personal data |
| **Data Map** | Interactive map of systems, processing, transfers; AI data map |
| **RoPA** | Processing activity register, purposes, lawful bases |
| **Assessments** | Threshold, DPIA, AI-DPIA, LIA, TIA |
| **Rights Requests** | DSAR queue, SLA timers, system tasks, AI erasure tasks |
| **Consent** | Consent records and enforcement status |
| **Retention** | Schedule, over-retention findings, legal holds |
| **Vendors & Transfers** | Processors, DPAs, transfer mechanisms |
| **Breaches** | Breach register, notification clocks |

## 6. Core entities owned by Privacy

| Entity | Key attributes |
|--------|----------------|
| `ProcessingActivity` | purpose[], lawful_basis, data_categories[], data_subjects[], recipients[], transfers[], retention, systems[] (asset urns), controller_role |
| `Purpose` | code, description, permitted_lawful_bases |
| `PrivacyAssessment` | type (Threshold / DPIA / AI-DPIA / LIA / TIA), subject_urn, risks[], mitigations[], dpo_opinion, outcome |
| `ConsentRecord` | subject_ref, purpose, notice_version, status, ts |
| `DSAR` | type, subject_ref, jurisdiction, received_at, due_at, tasks[], status |
| `RetentionRule` | data_category, purpose, jurisdiction, period, trigger |
| `Breach` | detected_at, categories, records_affected, risk_of_harm, notifications[], linked_incident |
| `Transfer` | from, to_country, mechanism, tia_id |

## 7. Key workflows

```mermaid
flowchart LR
    A[New AI use case in GOV] --> B{Personal data?<br/>from GOV classification}
    B -->|No| Z[Record N/A]
    B -->|Yes| C[Threshold assessment]
    C -->|High risk| D[AI-DPIA]
    C -->|Low| E[Update RoPA]
    D --> F[Privacy risks → RSK]
    D --> G[Mitigations → controls in CMP]
    D --> H{DPO sign-off}
    H -->|Residual high| I[Prior consultation with DPA]
    H -->|Approved| J[Gate passed in GOV]
    J --> E
```

```mermaid
flowchart LR
    R[DSAR received] --> V[Verify identity]
    V --> S[Locate data via subject index + GOV lineage]
    S --> T[System tasks: export / delete]
    S --> M{In AI training / RAG?}
    M -->|Yes| U[Suppress in RAG + flag for retrain / unlearning + output filter]
    T --> C[Respond within SLA]
    U --> C
    C --> L[Logged to AUD trail; SLA metric → CMP evidence]
```

## 8. Roles and RACI

| Activity | DPO / CPO | Privacy Analyst | Data / Process Owner | AI Product Owner | Security / IR | Legal | Internal Audit |
|----------|-----------|-----------------|---------------------|------------------|---------------|-------|----------------|
| Maintain RoPA | A | R | R | C | I | C | I |
| DPIA / AI-DPIA | A (opinion) | R | R | R | C | C | I |
| DSAR fulfilment | A | R | R | R (AI tasks) | I | C | I |
| Breach assessment and notification | A | R | C | C | R | R | I |
| Vendor privacy review | A | R | C | C | C | R | I |
| Privacy audit | I | I | I | I | I | I | A/R |

## 9. KPIs and KRIs

| Metric | Type | Target |
|--------|------|--------|
| RoPA coverage (systems with personal data mapped to an activity) | KPI | ≥ 95% |
| AI systems processing personal data with an approved DPIA | KPI | 100% before go-live |
| DSARs closed within SLA | KPI | ≥ 98% |
| Breaches notified within statutory timeline | KRI | 100% |
| Personal data assets without lawful basis / purpose | KRI | 0 |
| Over-retained personal data (records past retention) | KRI | trending to 0 |
| AI training datasets with unconsented / non-permitted-purpose records | KRI | 0 |
| Vendors processing personal data without DPA | KRI | 0 |

## 10. External integrations

Privacy suites (OneTrust, TrustArc, Securiti, BigID, Transcend) for import/export; discovery and classification engines; CMPs for consent (OneTrust, Didomi, Usercentrics); identity verification providers; ticketing; data platforms for deletion and masking APIs; ML pipelines (feature stores, training orchestrators) for consent filtering; vector databases (Pinecone, pgvector, Weaviate) for RAG suppression.

## 11. Interdependencies (summary)

| Direction | With | What flows |
|-----------|------|-----------|
| **← In** | Governance | Personal data classification, lineage, inventory, AI use-case intake, retention policy |
| **← In** | Risk | AI risk assessment inputs to DPIA; vendor risk; incident register |
| **← In** | Compliance | Privacy obligations and applicability; regulatory changes |
| **← In** | Audit | Decision logs for Art. 22 explanations; privacy audit findings |
| **Out →** | Governance | Purpose and lawful-basis tags on assets; retention rules; DPIA result as a gate decision |
| **Out →** | Risk | Privacy risks from DPIAs; breach events as incidents |
| **Out →** | Compliance | DSAR/breach SLA performance and RoPA as evidence; privacy control status |
| **Out →** | Audit | RoPA, DPIAs, DSAR and breach records as auditable subjects; log redaction rules |

Full detail: [Interdependencies](../integration/interdependencies.md).

## 12. Release scope

| Release | Scope |
|---------|-------|
| **MVP** | Data map from GOV, RoPA, purpose and lawful basis, threshold and DPIA / AI-DPIA, DSAR intake and workflow with SLA, breach register with clocks, processor register, retention schedule |
| **v2** | DSAR orchestration, AI erasure (RAG suppression, retrain queue), consent records and enforcement, LIA/TIA, transfers, PET tracking, retention enforcement, combined assessments |
| **v3** | Preference centre, consent signals (GPC/TCF), machine-unlearning verification, AI decision explanations for data subjects |
