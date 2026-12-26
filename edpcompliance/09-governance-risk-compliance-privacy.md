# 09. EDP Governance vs EDP Risk vs EDP Compliance vs EDP Privacy

How the four differ on the Enterprise Data Platform (EDP), where they overlap, and who leads when they meet.

> Record names and figures come from Attestra's **sample data**, not Rheem's real position. Targets are suggestions. Legal decides which laws apply.

---

## 1. In one line each

| | EDP Governance | EDP Risk | EDP Compliance | EDP Privacy |
|---|---|---|---|---|
| **Core question** | Who decides about this data, and by what rules? | What could go wrong on the platform, and how much can we accept? | Is the platform doing what it must, and can we prove it? | Are we treating people's data fairly and lawfully? |
| **In short** | Sets direction | Handles uncertainty | Meets obligations | Protects people |
| **Looks first at** | The **decision** | The **possible event** | The **requirement** | The **person** behind the data |

---

## 2. Full comparison

### 2.1 Purpose and scope

| Dimension | EDP Governance | EDP Risk | EDP Compliance | EDP Privacy |
|---|---|---|---|---|
| **Purpose** | Make EDP data owned, trusted and well managed | Keep platform, data and AI risk within agreed limits | Meet laws, contracts, standards and policies | Use personal data lawfully, fairly and only as needed |
| **EDP scope** | All tables, pipelines, data products and AI models | Anything on the EDP that could cause loss or harm | Data and systems covered by an obligation | Personal data only, including data inferred about a person |
| **Who it protects** | The organisation and its data users | The organisation, its goals and those it could harm | The organisation, and those the rules protect | The individual |
| **Main driver** | Business strategy | Risk appetite | External and internal obligations | Individual rights and privacy law |
| **How much choice?** | High. You set most of the rules | Medium. You decide how much risk to accept | Low for laws and contracts, higher for your own policies | Low where privacy law applies |
| **View of time** | Ongoing | Forward: what might happen | Present and past: is it met, and was it met? | The whole life of the data, from collection to deletion |

### 2.2 People and decisions

| Dimension | EDP Governance | EDP Risk | EDP Compliance | EDP Privacy |
|---|---|---|---|---|
| **Usually led by** | Chief Data Officer | Chief Risk Officer, with the CISO for security risk | Chief Compliance Officer | Privacy Officer, or Data Protection Officer where the law requires one |
| **Decision forum** | Data governance council | Risk Council | Compliance committee, with Legal | Privacy Officer, with Legal |
| **Done day to day by** | Data owners and stewards | Risk owners | Control owners | Data owners and privacy analysts |
| **Typical decision** | "Warranty Operations owns this table" | "We accept this risk until June" | "This law applies, and this control meets it" | "This data can't be used for marketing" |
| **Can a shortfall be accepted?** | Yes, with an approved exception | Yes, within appetite | Policies, yes. Laws, no | Only as the law allows |
| **Outside parties** | Data suppliers and partners | Insurers, key suppliers | Regulators, auditors, contract customers | Privacy regulators and the individuals themselves |

A Data Protection Officer must be independent. They advise and monitor, so they shouldn't also decide how the data is used.

### 2.3 Method and records

| Dimension | EDP Governance | EDP Risk | EDP Compliance | EDP Privacy |
|---|---|---|---|---|
| **Starting point** | An asset or a decision | A threat or a goal | An obligation | A purpose for using personal data |
| **Main steps** | Define, assign, approve, monitor | Identify, score, treat, monitor | Identify, map, test, prove | Map, justify, limit, respond, delete |
| **How it judges** | Owned, approved, fit for purpose | Likelihood x impact against appetite | Met, partly met or not met | Lawful, necessary, proportionate |
| **Main records** | Catalog, glossary, policies, council decisions | Risk register, treatment plans, risk indicators | Obligations register, control map, evidence | Record of processing, impact assessments, rights requests, breach log |
| **Typical controls** | Ownership check, review board, data contracts | Limits, early warnings, treatment plans | Required controls, tests, issue tracking | Masking, purpose checks, consent and opt-out, deletion |
| **What starts the work** | New data product, unclear owner, disputed definition | New threat, major change, indicator over its limit | New law or contract, failed control, audit | New use of personal data, a person's request, a breach |
| **Rhythm** | Daily stewardship, monthly council | Quarterly, more often for high risks | Daily automatic checks, periodic tests | Before each new use, plus legal deadlines |

### 2.4 Measures, standards and failure

| Dimension | EDP Governance | EDP Risk | EDP Compliance | EDP Privacy |
|---|---|---|---|---|
| **Headline measure** | Critical assets with an owner and classification | Risks above appetite with no approved treatment | Obligations on track, out of those that apply | Personal data uses with a valid purpose and legal basis |
| **Suggested target** | 100% | 0 | 100% of legal obligations | 100% before go-live |
| **Other measures** | Data quality, certified data products | Indicators in red, overdue treatments | Effective controls, current evidence, overdue issues | Requests answered on time, data past retention |
| **Standards** | DAMA-DMBOK, ISO/IEC 38505-1 | ISO 31000, COSO ERM, NIST AI RMF | ISO 37301, COSO Internal Control, ISO/IEC 27001 | ISO/IEC 27701, NIST Privacy Framework 1.1 |
| **Laws** | Few directly | Few directly, though some require risk assessments | DOE, EPA, CPSC and others | CCPA/CPRA, other US state laws, GDPR if it applies |
| **What good looks like** | People know who to ask, and trust the data | Few surprises | Proof is ready before anyone asks | People aren't surprised by how their data is used |
| **What failure looks like** | No owner, conflicting figures | Unexpected loss or outage | Fine, failed audit, lost contract | Harm to people, complaints, lost trust |

### 2.5 Databricks and Attestra

| Dimension | EDP Governance | EDP Risk | EDP Compliance | EDP Privacy |
|---|---|---|---|---|
| **Databricks features** | Unity Catalog ownership, tags, lineage | Alerts, system tables, monitoring | Policies, quality rules, audit logs | Sensitive data detection, masking, row filters, deletion jobs |
| **Menu in Attestra** | Governance | Risk | Compliance | **None.** Spread across EDP Areas, Obligations Register, and Incidents & Breaches |
| **Sample records** | 8 controls, 4 councils | 10 risks | 16 obligations, 17 controls | 4 processing records, 5 privacy obligations (OBL-001 to 004, OBL-007) |
| **Main gap today** | Tags aren't read from Databricks | Risk indicators are typed in, not live | Measures are stored values, not live | No screens for customer requests, consent or impact assessments |

---

## 3. The four views of each EDP area

The same area raises a different question for each.

| EDP area | EDP Governance asks | EDP Risk asks | EDP Compliance asks | EDP Privacy asks |
|---|---|---|---|---|
| **A01 Platform** | Is every asset registered with an owner? | What if an admin account is misused? | Are access, encryption and logging proven? | Who can see personal data, and do they need to? |
| **A02 Architecture** | Did the review board approve the design? | What if a region or supplier fails? | Does data stay in the regions we agreed? | Is personal data kept to a minimum by design? |
| **A03 Transformations** | Who approves changes to the logic? | What if a change corrupts key figures? | Do certified values match the lab source? | Is data masked, and used only for its purpose? |
| **A04 Pipelines** | Who owns the pipeline and its service level? | What if recall data arrives late? | Did the quality gate run, and is there proof? | Would we spot a personal data breach in time? |
| **A05 Data quality** | Who sets the quality rules? | Which bad data would hurt us most? | Do results meet the required threshold? | Is people's data accurate, and can it be corrected? |
| **A06 Lineage** | Can we trace data to its source? | What breaks if this table changes? | Can we trace a reported figure for an auditor? | Where has this person's data been copied? |
| **A07 Metadata** | Are tags complete and maintained? | What sensitive data is unlabelled? | Is retention enforced and evidenced? | Is each use in the record of processing? |
| **A08 Business context** | Are terms agreed and signed off? | What if two teams read a term differently? | Do definitions match the regulation? | Is the purpose and legal basis recorded? |
| **A09 AI context** | Which sources may AI use? | What if AI leaks data or gives wrong advice? | Are prompts and answers logged as required? | Is personal data kept out of prompts and answers? |
| **A10 Data modeling** | Do models follow our standards? | What if a schema change breaks reports? | Are changes checked and approved? | Do we need this personal field at all? |

---

## 4. One example, four views

The table `legacy_rebate_leads_2021` holds old customer leads. In the sample data it is 64 days past its retention period.

| | EDP Governance | EDP Risk | EDP Compliance | EDP Privacy |
|---|---|---|---|---|
| **Asks** | Who owns this table, and why is it still here? | What if it leaks? | Which requirement isn't met? | Do we still have a reason to hold these people's data? |
| **Finds** | The retention rule wasn't followed | Residual score 15, above the appetite of 10 | The retention control is deficient | The rebate purpose has ended |
| **Does** | Confirms the owner and the rule | Plans the treatment and watches the indicator | Opens an issue, then retests after the fix | Requires deletion, unless a legal hold applies |
| **Record** | CTL-GOV-06 | RSK-001 | CTL-A07-01, ISS-002 | OBL-004, ROPA-001 |
| **Done when** | The table has an owner and a followed rule | The score is back within appetite | An independent retest passes | The data and its copies are gone |

**One action, deleting the table and keeping proof, is the main fix for all four.** Record it once and link it to each, instead of running four separate fixes.

Privacy also finds something the others could miss. The table's purpose is `marketing_legacy`, but its processing record (ROPA-001) covers warranty service and safety notices, not marketing.

---

## 5. How they work together

```mermaid
flowchart LR
    G[EDP Governance<br/>owners, rules, inventory] --> R[EDP Risk<br/>what matters most]
    G --> C[EDP Compliance<br/>controls and proof]
    G --> P[EDP Privacy<br/>purpose and rights]
    P -->|harm to people| R
    P -->|privacy duties| C
    R -->|what to test first| C
    C -->|control results| R
    R -->|decisions needed| G
    C -->|policy gaps| G
```

### Where they overlap

| Pair | They share | The difference |
|---|---|---|
| Governance and Compliance | Policies | Governance **writes** the rule. Compliance **checks** it is met |
| Governance and Risk | Exceptions | Governance **owns the rule**. Risk **sizes the danger** of not following it |
| Governance and Privacy | Classification, retention | Governance covers **all** data. Privacy adds purpose, legal basis and rights for **personal** data |
| Risk and Compliance | Controls | Risk asks if we are **safe enough**. Compliance asks if we **meet the requirement** |
| Risk and Privacy | Assessments | Risk looks mainly at harm to the **organisation**. Privacy looks first at harm to the **person** |
| Compliance and Privacy | Privacy laws | Compliance proves the law is met. Privacy also asks if the use is **fair** |

**Audit is separate from all four.** It checks each one independently and runs none of them. See [04 Compliance assurance](04-compliance-assurance.md).

### One does not guarantee another

| You can be | Example |
|---|---|
| Compliant but still at risk | Every required control passes, but no rule covers a new type of attack |
| Well governed but not compliant | Every table has an owner, but nobody noticed a new law |
| Low risk but not compliant | A missed report causes no harm, but filing it was a legal duty |
| Secure but not private | Data is encrypted, but used for a purpose customers were never told about |

---

## 6. Who leads?

| Situation on the EDP | Leads | Supports |
|---|---|---|
| Two reports define "active customer" differently | Governance | - |
| A table has no owner | Governance | Compliance |
| A new AI use is proposed | Governance (AI review board) | Privacy, Risk, Compliance |
| A key cloud supplier may fail | Risk | Governance, Compliance |
| A team wants to delay fixing a control | Risk. Legal must agree if a law is involved | Compliance |
| A new law is announced | Compliance, with Legal | All |
| An auditor or regulator asks for proof | Compliance, with Legal | All |
| Marketing wants to use warranty data | Privacy | Governance |
| A customer asks for their data to be deleted | Privacy | Governance, Compliance |
| Personal data is exposed | Security and Privacy **at once**, with Legal | Risk, Compliance |

---

**Back to:** [Guide index](README.md)
