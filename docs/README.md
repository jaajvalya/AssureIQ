# AssureIQ — Enterprise Data & AI Governance Platform

AssureIQ is one platform for **Governance, Risk, Compliance, Audit and Privacy (GRCAP)** across enterprise **data and AI**. Each solution is its own page (module) in the platform. All five share one asset inventory, one control library, one evidence store and one workflow engine, so a change in one module shows up in the others.

---

## 1. Solution modules

| # | Module | Route | Purpose (one line) | Coverage doc |
|---|--------|-------|--------------------|--------------|
| 1 | **Governance** | `/governance` | Know what data and AI you have, who owns it, and which policies apply | [coverage/01-governance-coverage.md](coverage/01-governance-coverage.md) |
| 2 | **Risk** | `/risk` | Identify, assess, treat and monitor data and AI risk | [coverage/02-risk-coverage.md](coverage/02-risk-coverage.md) |
| 3 | **Compliance** | `/compliance` | Map regulations and standards to controls and prove you meet them, continuously | [coverage/03-compliance-coverage.md](coverage/03-compliance-coverage.md) |
| 4 | **Audit** | `/audit` | Plan and run independent assurance, manage findings, keep tamper-evident trails | [coverage/04-audit-coverage.md](coverage/04-audit-coverage.md) |
| 5 | **Privacy** | `/privacy` | Run privacy-by-design: RoPA, DPIA, consent, data subject rights, breach handling | [coverage/05-privacy-coverage.md](coverage/05-privacy-coverage.md) |

## 2. Cross-cutting documents

| Document | What it covers |
|----------|----------------|
| [approach/build-approach.md](approach/build-approach.md) | Architecture, shared services, tech stack, security, delivery phases, team, NFRs |
| [integration/interdependencies.md](integration/interdependencies.md) | Shared object model, dependency matrix, event catalogue, end-to-end flows across modules |

## 3. Platform at a glance

```mermaid
flowchart TB
    subgraph UX["Platform shell (one UI, SSO, RBAC)"]
        GOV[Governance]
        RSK[Risk]
        CMP[Compliance]
        AUD[Audit]
        PRV[Privacy]
    end

    subgraph CORE["Shared core services"]
        INV[(Unified Asset Inventory<br/>Data + AI + Vendors)]
        UCF[(Unified Control Framework<br/>Controls ↔ Obligations)]
        EVD[(Evidence Store<br/>WORM, hashed)]
        WF[Workflow & Approvals]
        POL[Policy Engine<br/>policy-as-code]
        ISS[(Issues, Findings, Exceptions)]
        GRAPH[(Governance Knowledge Graph)]
        BUS[[Event Bus]]
    end

    subgraph SRC["Connectors"]
        C1[Data platforms<br/>Snowflake, Databricks, BigQuery, S3, ADLS]
        C2[AI/ML platforms<br/>SageMaker, Vertex, Azure ML, MLflow, LLM gateways]
        C3[Enterprise systems<br/>IAM, ITSM, HRIS, CMDB, SIEM, Ticketing]
    end

    UX --> CORE
    SRC --> BUS --> CORE
```

## 4. Standards this platform aligns to

| Area | Primary standards and regulations |
|------|-----------------------------------|
| Data governance | DAMA-DMBOK 2, EDM Council DCAM v2 and CDMC, ISO/IEC 38505-1, ISO 8000, ISO/IEC 25012, BCBS 239 |
| AI governance | ISO/IEC 42001:2023 (AIMS), NIST AI RMF 1.0 + GenAI Profile (NIST AI 600-1), EU AI Act (Reg. 2024/1689), ISO/IEC 42005 (AI impact assessment), ISO/IEC 5259 (data quality for AI), OECD AI Principles |
| Risk | ISO 31000:2018, COSO ERM 2017, ISO/IEC 23894:2023 (AI risk), FAIR, SR 11-7 / OCC 2011-12 (model risk), MITRE ATLAS, OWASP Top 10 for LLM Apps |
| Compliance and security | ISO/IEC 27001:2022, SOC 2 (TSC 2017), NIST CSF 2.0, NIST SP 800-53 r5, PCI DSS v4.0, HIPAA, DORA, NIS2, OSCAL |
| Audit | IIA Global Internal Audit Standards (2024), IIA Three Lines Model, COSO Internal Control 2013, COBIT 2019, ISAE 3000/3402, ISO 19011 |
| Privacy | GDPR, UK GDPR, CCPA/CPRA, India DPDP Act 2023, LGPD, PIPL, ISO/IEC 27701, ISO/IEC 29100, NIST Privacy Framework 1.0, IAB TCF / Global Privacy Control |

## 5. Suggested repository layout

```text
docs/
├── README.md                          ← you are here
├── coverage/
│   ├── 01-governance-coverage.md
│   ├── 02-risk-coverage.md
│   ├── 03-compliance-coverage.md
│   ├── 04-audit-coverage.md
│   └── 05-privacy-coverage.md
├── approach/
│   └── build-approach.md
└── integration/
    └── interdependencies.md
```
