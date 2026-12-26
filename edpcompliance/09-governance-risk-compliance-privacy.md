# 09. Governance vs Risk vs Compliance vs Privacy

How the four areas differ on the Enterprise Data Platform (EDP), and where they meet.

**In one line each:**

- **Governance** decides who is accountable for data and which rules apply.
- **Risk** works out what could go wrong and how much of it we accept.
- **Compliance** makes sure we meet our obligations, and can prove it.
- **Privacy** protects the people the data is about.

> Records such as CTL-A07-01 are from Attestra's sample data. Targets are suggestions.

---

## 1. Purpose and scope

| Dimension | EDP Governance | Risk | Compliance | Privacy |
|---|---|---|---|---|
| **Main question** | Who decides, and by what rules? | What could go wrong, and is that acceptable? | Are we meeting our obligations, and can we prove it? | Are we treating people's data fairly and lawfully? |
| **Purpose** | Make data trusted, owned and usable | Reduce uncertainty to an accepted level | Meet laws, contracts, standards and policies | Protect individuals and their rights |
| **Who it protects** | The organisation's data and decisions | The organisation's goals | The organisation's licence to operate | The individual |
| **Data covered** | All EDP data and AI assets | Any data or system that could cause harm or loss | Whatever an obligation covers | Personal data only |
| **Starting point** | Business strategy and data needs | Goals, threats and weaknesses | Laws, contracts, standards, policies | Personal data and the reason for using it |
| **Nature** | Directs | Predicts and prioritises | Verifies | Protects |
| **How much choice?** | High: we set the rules | Medium: we choose how much risk to accept | Low for laws and contracts, higher for our own policies | Low: rights and duties are set by law |
| **Can we accept a shortfall?** | Yes, with an approved exception | Yes, within risk appetite | Not for a law. Policy exceptions are possible | Not where the law or a person's rights are affected |

## 2. People and decisions

| Dimension | EDP Governance | Risk | Compliance | Privacy |
|---|---|---|---|---|
| **Typically led by** | Chief Data Officer | Chief Risk Officer, with the CISO for security risk | Chief Compliance Officer or compliance lead | Chief Privacy Officer, or Data Protection Officer where the law requires one |
| **Done day to day by** | Data owners and stewards | Risk owners in each team | Control owners | Data owners and privacy analysts |
| **Decision forum** | Data Governance Council | Risk Council | Compliance committee or Risk Council | Privacy lead, with Legal |
| **Typical decision** | "Warranty Operations owns this table." | "This risk is above our limit. Fix it by March." | "This law applies, and these controls meet it." | "Marketing may not use this data for offers." |
| **Outside parties** | Data suppliers and partners | Insurers, lenders, key suppliers | Regulators, auditors, customers under contract | Privacy regulators and the individuals themselves |
| **Line of defence** | Mostly first line, with second-line rules | Second line sets the method. First line owns the risks | Second line | Second line. The first line carries out the work |

Internal Audit is the third line for all four. It checks them and owns none of them.

## 3. How the work is done

| Dimension | EDP Governance | Risk | Compliance | Privacy |
|---|---|---|---|---|
| **Main standards** | DAMA-DMBOK, ISO/IEC 38505-1, EDM Council CDMC | ISO 31000, COSO ERM, NIST AI RMF | ISO 37301, COSO Internal Control, ISO/IEC 27001 | ISO/IEC 27701, ISO 31700-1, NIST Privacy Framework 1.1 |
| **Main laws** | Usually none directly. It supports the others | Few directly. Some laws require risk assessments | DOE, EPA and CPSC rules, plus contracts | CCPA/CPRA and other US state laws. GDPR if it applies |
| **Core steps** | Define, assign, approve, oversee | Identify, score, treat, monitor | Identify, map, test, prove | Map, assess, limit, honour requests |
| **Main assessment** | Maturity and data quality review | Likelihood x impact, before and after controls | Control test and gap analysis | Privacy impact or risk assessment |
| **Typical controls** | Ownership, classification, quality rules, review boards | Limits, warning indicators, treatment plans | Required controls, testing, evidence | Purpose limits, masking, retention, consent and opt-out |
| **Main records** | Asset inventory, glossary, policies, council decisions | Risk register, appetite statement | Obligations register, control map, evidence | Record of processing, privacy assessments, request log, notices |
| **What starts the work** | New data product, domain or owner | New threat, change or incident | New law, contract or audit | New use of personal data, a request from a person, a breach |
| **Rhythm** | Monthly council, daily stewardship | Quarterly review, more often for high risks | Set by the law and by control risk | Before each new use, plus legal deadlines |
| **Databricks features** | Unity Catalog, tags, lineage | Alerts and monitoring that feed indicators | Policies, quality rules, audit logs, system tables | Masking, row filters, sensitive data detection, deletion jobs |

## 4. Measuring and failing

| Dimension | EDP Governance | Risk | Compliance | Privacy |
|---|---|---|---|---|
| **Headline measure** | Critical assets with an owner and classification | Risks above appetite with no approved treatment | Obligations on track / obligations that apply | Personal data uses with an approved purpose and assessment |
| **Other measures** | Data quality, catalogue coverage | Overdue treatments, indicators in red | Effective controls, current evidence, overdue issues | Requests closed on time, data past retention |
| **Suggested target** | 100% of critical assets | 0 | 100% of legal obligations | 100% before go-live |
| **What "good" looks like** | Everyone knows whose data it is and trusts it | No surprises, and conscious choices | Proof is ready before anyone asks | People would not be surprised by how we use their data |
| **What failure looks like** | Conflicting figures, no owner, duplicate data | Unexpected loss or outage | Fine, failed audit, lost contract, recall | Harm to people, complaints, breach notices, lost trust |
| **Who is hurt first** | Business teams | The organisation | The organisation | The individual |
| **First response** | Assign an owner and fix the rule | Reassess and treat | Contain, check reporting duties, fix, retest | Contain, assess harm to people, notify if required |

---

## 5. One example, four views

A sample table, `legacy_rebate_leads_2021`, still holds customer data past its retention period.

| | EDP Governance | Risk | Compliance | Privacy |
|---|---|---|---|---|
| **What they ask** | Who owns this table, and what is its retention rule? | How likely is a leak, and how bad would it be? | Which obligation is broken, and what is the proof? | Whose data is it, and do we still have a reason to hold it? |
| **What they do** | Assign an owner and set the retention tag | Score it. Sample risk RSK-001 is 15 against a limit of 10 | Mark the control deficient (CTL-A07-01) and track the issue (ISS-002) | Decide to delete it, unless a legal hold applies |
| **What they produce** | Updated catalogue entry | Treatment plan with a date | Failed test, then retest evidence | Deletion decision and proof of deletion |
| **Finished when** | The table has an owner and a rule | The risk is back within the limit | An independent retest passes | The data is gone, including copies |

---

## 6. Where they overlap

| Areas | They share | The difference |
|---|---|---|
| Governance and Compliance | Policies and controls | Governance **sets** the rule. Compliance **checks** it is met |
| Governance and Risk | Exceptions and priorities | Governance **owns the rule**. Risk **sizes the danger** of not following it |
| Risk and Compliance | Control testing | Risk asks if we are **safe enough**. Compliance asks if we **meet the requirement** |
| Compliance and Privacy | Privacy laws | Compliance proves the **organisation** met the law. Privacy also asks if the use is **fair to the person** |
| Governance and Privacy | Classification, purpose, retention | Governance covers **all data**. Privacy covers **personal data** and adds people's rights |
| Risk and Privacy | Impact assessments | Risk measures harm to the **organisation**. Privacy measures harm to the **individual** |

### One does not guarantee another

| It is possible to be | Example |
|---|---|
| Compliant but still at risk | Every required control passes, but a new type of attack isn't covered by any rule |
| Well governed but not compliant | Every table has an owner, but nobody noticed that a new law applies |
| Secure but not private | Data is encrypted and access is controlled, but it is used for a purpose customers were never told about |
| Low risk but not compliant | A missed report causes no harm, but filing it was a legal duty |

### How they feed each other

```mermaid
flowchart LR
    G[Governance<br/>owners, rules, classification] --> P[Privacy<br/>purpose, rights, assessments]
    G --> C[Compliance<br/>obligations, controls, evidence]
    P -->|privacy duties and proof| C
    P -->|harm to people| R[Risk<br/>scores, appetite, treatment]
    C -->|control results| R
    R -->|priorities and limits| G
```

---

## 7. Where each one is in Attestra

| Area | Menu | Main pages | Gap |
|---|---|---|---|
| **EDP Governance** | Governance | Governance Controls, Councils & Charters, Domain Stewardship, EDP Areas | Not reviewed for this guide |
| **Risk** | Risk | Risk Register, Exceptions & Waivers, Incidents & Breaches, Issues & Remediation | Not reviewed for this guide |
| **Compliance** | Compliance | Obligations Register, Controls & Mapping, Policy-as-Code & Gates, Monitoring & Measures, Compliance Config | See [07](07-rollout-and-attestra-gaps.md#4-gaps-to-close) |
| **Privacy** | **No menu of its own** | Processing records are on the EDP Areas page. Breaches are under Risk | No pages for customer requests, consent or privacy assessments |

Privacy is planned as a separate module in [Privacy coverage](../docs/coverage/05-privacy-coverage.md), but it has not been built.

---

## 8. Who to ask

| Question | Ask |
|---|---|
| Who owns this table? | Governance |
| Two reports show different numbers. Which is right? | Governance |
| Can we go live with this known weakness? | Risk. Add Compliance if a law or contract is involved |
| Does this new law affect us? | Compliance, with Legal |
| What do we show the auditor? | Compliance |
| Can we use warranty data for marketing? | Privacy |
| A customer wants their data deleted. What now? | Privacy |
| Customer data was sent to the wrong place. | Security and Privacy **at once**, with Legal. Then Risk and Compliance |

---

**Back to:** [Guide index](README.md)
