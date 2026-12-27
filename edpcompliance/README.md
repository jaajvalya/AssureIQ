# EDP Compliance Guide

How to identify, build, measure and prove compliance for the Enterprise Data Platform (EDP), using recognised standards.

## Where to start

| Your question | Read |
|---|---|
| What is the overall method, and who does what? | [01 Approach and operating model](01-approach-and-operating-model.md) |
| Which laws, standards and contracts apply, and which controls do they need? | [02 External compliance](02-external-compliance.md) |
| Which of our own policies apply, and which controls do they need? | [03 Internal compliance](03-internal-compliance.md) |
| How do we prove that the controls work? | [04 Compliance assurance](04-compliance-assurance.md) |
| How do we set up controls so that compliance is built in? | [05 Compliance by design](05-compliance-by-design.md) |
| How do we measure, on schedule and on request, by hand and automatically? | [06 Compliance measurement](06-compliance-measurement.md) |
| What do we do first, and what is missing in Attestra? | [07 Rollout plan and Attestra gaps](07-rollout-and-attestra-gaps.md) |
| Which forms and registers do we need? | [08 Templates](08-templates.md) |
| How do governance, risk, compliance, privacy and audit differ? | [09 EDP Governance vs EDP Risk vs EDP Compliance vs EDP Privacy vs EDP Audit](09-governance-risk-compliance-privacy.md) |
| How are the adherence numbers calculated in Databricks? | [EDP compliance and metrics](edp-compliance.md) |

## How this matches the original notes

| Note | File |
|---|---|
| Identifying the applicable controls: external compliance | 02 |
| Identifying the applicable controls: internal compliance | 03 |
| Identifying the applicable controls: compliance assurance | 04 |
| Setting up and configuring controls: compliance by design | 05 |
| Periodic and ad hoc measurement: manual, automatic, scheduled | 06 |

## The whole workflow on one page

```mermaid
flowchart TD
    A[1 Identify<br/>laws, contracts, standards, policies] --> B{2 Does it<br/>apply to us?}
    B -- No --> B1[Record why, and<br/>when to check again]
    B -- Yes --> C[3 Write testable<br/>requirements]
    C --> D[4 Choose or design<br/>a control]
    D --> E[5 Build it into<br/>the platform]
    E --> F{6 Does it pass<br/>before go-live?}
    F -- No --> E
    F -- Yes --> G[7 Measure<br/>scheduled, automatic, manual, ad hoc]
    G --> H{8 On target?}
    H -- Yes --> I[9 Keep evidence<br/>and report]
    H -- No --> J[Fix, then retest<br/>by someone else]
    J --> G
    I --> K[10 Independent audit]
    K --> L[11 Management review]
    L --> A
    M[Law, product, data<br/>or system changes] --> A
```

## Three things to know first

1. **The figures are sample data.** Records such as OBL-008 or CTL-A04-01 come from the Attestra sample database, not from Rheem's real position.
2. **Legal decides what applies.** These files list what to check. They are not legal advice. Dates of laws were checked on 27 December 2026 and can change.
3. **SQL and configuration are examples.** They follow the Microsoft documentation but have not been run on your Databricks workspace.
