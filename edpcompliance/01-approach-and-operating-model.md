# 01. Approach and Operating Model

The method behind the other files: which standards it follows, the stages, who decides, and what happens when.

---

## 1. The standards to follow

You don't need to adopt every framework. Use one as the backbone and the rest for specific jobs.

| Job | Standard | What you take from it |
|---|---|---|
| **Backbone: run compliance as a system** | ISO 37301:2021 | Identify obligations (4.5), assess compliance risk (4.6), measure (9.1), audit (9.2), management review (9.3), improve (10) |
| Judge whether the system works | ISO 37302:2025 | Indicators for evaluating effectiveness. Guidance only, not certifiable |
| Design internal controls | COSO Internal Control Framework (2013) | Preventive and detective controls, monitoring, separation of duties |
| Security controls | ISO/IEC 27001:2022, NIST CSF 2.0 | Control lists and outcomes to compare against |
| Privacy by design | ISO 31700-1:2023, NIST Privacy Framework 1.1 (December 2026) | Privacy through the whole life of a consumer product |
| AI | ISO/IEC 42001:2023, NIST AI RMF 1.0 | Controls for AI data, models and assistants |
| Test controls | NIST SP 800-53A Rev. 5 | Three ways to assess: examine, interview, test |
| Build measures | NIST SP 800-55 Volumes 1 and 2 (December 2024) | How to choose, define, collect and act on measures |
| Monitor continuously | NIST SP 800-137 | How often to check, based on risk |
| Audit | ISO 19011:2026, IIA Global Internal Audit Standards (effective January 2025) | Audit planning, independence and reporting |
| Who is responsible | IIA Three Lines Model (2020) | Separates doing, overseeing and checking |

**A useful external test.** US prosecutors ask three questions about a compliance programme (Department of Justice, updated September 2024): is it well designed, is it properly resourced and empowered, and does it work in practice? Files 02, 03 and 05 cover the design. This file covers resourcing. Files 04 and 06 cover whether it works.

---

## 2. Three categories, one control library

| Category | The question it answers | Source of the rule | Who can change the rule |
|---|---|---|---|
| **External** | What must we do because others require it? | Laws, contracts, and standards we commit to | The regulator, the other party or the standards body |
| **Internal** | What have we decided to require of ourselves? | Policies, data standards, security standards, procedures | Your own policy owners |
| **Assurance** | How do we know the other two are working? | Audit, testing, evidence and remediation rules | Compliance and Internal Audit |

**Keep one control library, not three.** A single masking control can meet a privacy law (external), your classification policy (internal), and be tested by audit (assurance). Three copies of it would drift apart.

```mermaid
flowchart LR
    E[External<br/>privacy law] --> C[One control<br/>mask personal data]
    I[Internal<br/>classification policy] --> C
    C --> A[Assurance<br/>test, evidence, audit]
```

---

## 3. The stages

| Stage | Input | Activity | Output | Done when |
|---|---|---|---|---|
| **1. Identify** | Business, products, data, locations, contracts | List every possible obligation | Obligation long list | Legal confirms no major source was missed |
| **2. Decide** | Long list | Decide what applies, to which data, in which role | Applicability register | Every item has a decision, reason, approver and review date |
| **3. Translate** | Applicable obligations | Rewrite each as true-or-false statements | Requirements list | A tester could check each one without asking what it means |
| **4. Map** | Requirements | Match to existing controls, design missing ones | Control map and gap list | Every requirement has a control or a dated gap plan |
| **5. Build** | Control designs | Put controls into the platform and process | Working controls | Each control passes a test in a non-production environment |
| **6. Measure** | Working controls | Collect results on schedule and on request | Measures and evidence | Every key control has a current result |
| **7. Respond** | Failures | Fix, accept for a limited time, or stop the activity | Closed issues | Retest passed by someone other than the fixer |
| **8. Assure** | Everything above | Independent audit | Audit opinion and findings | Findings agreed with owners |
| **9. Improve** | Results and changes | Management review | Decisions, budget, updated scope | Actions assigned and dated |

### What restarts the cycle

Don't wait for the annual review when any of these happen:

- A law, standard or contract changes.
- You launch a product, enter a new state or country, or start selling through a new partner.
- You collect a new type of data, or use existing data for a new purpose or for AI.
- A system, cloud region or key supplier changes.
- An incident, a failed audit or a regulator's question shows a weakness.

---

## 4. Principles

1. **Law first, data second, tool last.** Buy or configure tools only after you know the requirement.
2. **Prevent before detecting.** A blocked mistake costs less than a reported one.
3. **One owner per control.** Shared ownership means nobody fixes it.
4. **No evidence, no pass.** A control without current proof is unproven, not effective.
5. **The strictest applicable rule wins** when several cover the same data, unless Legal decides otherwise.
6. **Effort follows risk.** Check high-risk controls often, and low-risk ones less often.
7. **Doing, overseeing and auditing are separate.** Nobody approves or tests their own work.
8. **Record "does not apply" too.** An unexplained gap looks the same as an oversight.

---

## 5. Who does what

### Three lines

| Line | Who | Role |
|---|---|---|
| Governing body | Board or its committee | Sets risk appetite, holds management to account |
| **First line** | Data owners, stewards, platform and pipeline teams | Own and run the controls |
| **Second line** | Compliance, Legal, Privacy, Information Security, Risk | Set the rules, advise, challenge, monitor |
| **Third line** | Internal Audit | Checks independently and reports to the governing body |

### Responsibility chart

R = does the work, A = accountable, C = consulted, I = informed. Each row has one A.

| Activity | Legal | Compliance lead | Data owner | Platform team | Security | Internal Audit | Risk Council |
|---|---|---|---|---|---|---|---|
| List obligations | R | A | C | I | C | I | I |
| Decide if a law applies | A/R | R | C | I | C | I | I |
| Write testable requirements | C | A/R | R | C | C | I | I |
| Design a control | C | A | R | R | R | I | I |
| Build and run a control | I | C | A | R | C | I | I |
| Approve a control before go-live | C | A/R | R | C | C | I | I |
| Set targets | C | R | C | C | C | I | A |
| Run scheduled measures | I | A | I | R | C | I | I |
| Fix a failure | I | C | A/R | R | C | I | I |
| Accept a risk for a limited time | C | R | R | I | C | I | A |
| Independent audit | I | C | C | C | C | A/R | I |

Internal Audit is informed about control design, not consulted for approval. If it helped design a control, it could not audit that control independently.

---

## 6. The compliance calendar

| When | Activity | Led by |
|---|---|---|
| Continuous | Automatic blocks on access, pipelines, code changes and AI use | Platform team |
| Daily | Automatic checks. Failures go to owners | Platform team |
| Weekly | Review failures, overdue issues and expiring evidence | Compliance lead |
| Monthly | Adherence report. Review new laws and changes | Compliance and Legal |
| Quarterly | Access review, manual control tests, board summary, exceptions review | Data owners and Compliance |
| Every six months | Independent testing of high-risk controls | Second line |
| Yearly | Full applicability review, policy review, audit plan, management review | Compliance, Legal, Audit |
| On an event | See "What restarts the cycle" above | Whoever sees it first tells Compliance |

These frequencies are a starting point. Some laws set their own, and those take priority.

---

## 7. How to know the method is working

| Sign | Healthy | Warning |
|---|---|---|
| Obligations with a recorded decision | 100% | Any marked "to be confirmed" for more than 90 days |
| Requirements without a control | None, or each with a dated plan | A gap with no owner |
| Failures found by your own checks | Most of them | Most are found by auditors, customers or regulators |
| Repeat failures | Rare | The same issue reopens |
| Exceptions | Few, all with end dates | Repeatedly renewed |
| Owners | Can explain their control | Learn about it during the audit |

The 90-day limit is a suggestion. Set your own with Legal.

---

**Next:** [02 External compliance](02-external-compliance.md)
