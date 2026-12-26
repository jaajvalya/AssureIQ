# 03. Internal Compliance

How to turn your own policies, standards and procedures into controls people can follow and you can test.

---

## 1. Why it matters

Internal rules do three jobs:

1. **Carry external duties into daily work.** An engineer follows the masking standard, not the privacy law itself.
2. **Cover risks no law covers**, such as poor data quality or unclear ownership.
3. **Show intent.** Regulators and auditors compare what you wrote with what you did. A policy nobody follows is worse than a simpler one that everyone does.

---

## 2. The document hierarchy

Keep the levels separate. Mixing them is the usual reason policies become long and ignored.

```mermaid
flowchart TD
    P[Policy<br/>what we require and why] --> S[Standard<br/>measurable minimum]
    S --> R[Procedure<br/>steps and roles]
    R --> C[Control<br/>built into system or process]
    C --> E[Evidence]
```

| Level | Example | Approved by | Review |
|---|---|---|---|
| Policy | "Personal data must be protected from unnecessary access." | Executive or Risk Council | Yearly |
| Standard | "Columns tagged `pii` are masked for everyone outside the approved group." | Data governance council | Yearly, or when technology changes |
| Procedure | "How to request access to unmasked data." | Process owner | Yearly, or when steps change |
| Control | Masking policy on the production catalog | Control owner and Compliance | On every change |

---

## 3. Procedure

### Step 1. Collect every internal rule

Include policies, standards, architecture decisions, data contracts, runbooks and rules that exist only as habit. For each, record the owner, version, approval date, scope and last review.

### Step 2. Clean them up

| What you find | Action |
|---|---|
| Two rules disagree | Policy owners decide. Keep one |
| No owner | Assign one or retire the rule |
| Not reviewed for over a year | Review now |
| Cannot be tested | Rewrite it |
| Stricter than the law with no reason | Confirm it is intended. You will be held to it |
| Weaker than the law | Fix it first |

### Step 3. Trace each rule upward

Link each policy to the law, contract or risk behind it. A rule with no link is either there for a business reason, which you should write down, or no longer needed.

### Step 4. Write testable rules

A good rule names who, what, when and how it is checked.

| Vague | Testable |
|---|---|
| Data should be classified | Every production table has a `classification` tag before anyone is granted access |
| Remove access promptly | A leaver's access is removed within 4 hours of their leaving time |
| Data should be good quality | A run that fails a critical rule does not publish data |
| Review access regularly | Every sensitive data group is reviewed each quarter, and unapproved members are removed within 5 working days |

### Step 5. Map rules to controls

Reuse the controls from external compliance. Create new ones only for rules nothing covers.

### Step 6. Approve, publish and train

1. The policy owner and Compliance approve.
2. Publish in one place, with the old version archived.
3. Tell the people affected what changes for them.
4. Train by role. Engineers need different training from data owners.
5. Record who completed it.

### Step 7. Handle exceptions

Someone will need to break a rule. Make it visible and temporary.

```mermaid
flowchart LR
    A[Request<br/>reason, scope, end date] --> B[Compliance assesses risk]
    B --> C{Approve?<br/>not by the requester}
    C -- No --> D[Follow the rule]
    C -- Yes --> E[Add a temporary safeguard]
    E --> F[Monitor]
    F --> G{End date}
    G --> H[Fixed: close]
    G --> I[Not fixed:<br/>new request, higher approval]
```

Rules for exceptions:

- 90 days at most, unless a senior approver agrees otherwise.
- Always an end date, an owner and a temporary safeguard.
- Never extended automatically.
- **An internal exception cannot waive a law.** If the rule exists because of a law or contract, Legal must be involved.
- Reported next to the adherence figure, not counted as a pass.

### Step 8. Review

Review each policy yearly. Review it sooner after an incident, a repeated failure, or many exceptions to the same rule. Frequent exceptions usually mean the rule is wrong or the approved route is too slow.

---

## 4. Control catalogue for the EDP

Four groups of internal rules, using the controls already in Attestra. "Suggested check" is a starting point.

### 4.1 Enterprise policies

| Rule | Control | Type | Suggested check |
|---|---|---|---|
| Classify and mask sensitive data | CTL-A03-01 Masking by tag | Prevent | Daily, automatic |
| Use data only for its stated purpose | CTL-A03-02 Purpose check | Prevent | Each request, automatic |
| AI uses approved sources only | CTL-A09-01 Approved AI sources | Prevent | Each indexing job, automatic |
| No personal or restricted data in AI prompts and answers | CTL-A09-02 Leakage filter | Prevent | Each prompt, automatic |
| AI uses are approved first | CTL-GOV-07 AI review board | Prevent | Each release, manual |

### 4.2 Data governance standards

| Rule | Control | Type | Suggested check |
|---|---|---|---|
| Every asset is registered with an owner | CTL-A01-01 Inventory, CTL-GOV-02 Ownership | Prevent | Daily, automatic |
| Bad data does not reach reports | CTL-A04-01 Quality gate | Prevent | Each run, automatic |
| Figures match their source | CTL-A03-03 Reconciliation | Detect | Daily, automatic |
| Important data can be traced to its source | CTL-A06-01 Lineage | Detect | Weekly, automatic |
| Data is deleted on time | CTL-A07-01 Retention, CTL-GOV-06 Disposal | Detect | Daily, automatic |
| Terms and purposes are defined | CTL-A08-01 Glossary, CTL-GOV-04 Data product sign-off | Direct | Monthly, manual sample |
| AI training data is checked for bias | CTL-A05-01 Bias check | Prevent | Each release, partly manual |
| Shared data has an agreement | CTL-GOV-05 Sharing agreement | Prevent | Each share, automatic |

### 4.3 Security standards

| Rule | Control | Type | Suggested check |
|---|---|---|---|
| Least access needed | CTL-A01-02 Tag-based access | Prevent | Daily, automatic. Quarterly manual review |
| Encryption, no passwords in code | CTL-A01-03 Encryption and secret scan | Prevent | Each commit and daily, automatic |
| Activity is logged and kept | CTL-A01-04 Audit log | Detect | Daily, automatic |
| Data stays in approved regions | CTL-A02-01 Data location | Prevent | Each change, partly manual |

### 4.4 Operating procedures

| Rule | Control | Type | Suggested check |
|---|---|---|---|
| Changes are reviewed | CTL-GOV-03 Architecture review, CTL-GOV-08 Change approval | Prevent | Each change |
| Breaking changes are blocked | CTL-A10-01 Schema check | Prevent | Each commit, automatic |
| Leadership oversees data | CTL-GOV-01 Council attestation | Direct | Quarterly, manual |
| Incidents are reported on time | **No control in the library** | - | Add one. Test with a yearly exercise |
| Law changes are assessed on time | **No control in the library** | - | Add one. Monthly check |

The last two exist as settings on Attestra's **Compliance Config** page (SOP-BREACH and SOP-REGCHG), but there is no control behind them to test.

**Clean up:** `CTL-ORPH-01` (legacy test-bench archive check) supports no obligation and was never tested. Link it to the DOE record-keeping requirement if that is its purpose, or retire it.

---

## 5. Worked example: classification and masking policy

| Step | Result |
|---|---|
| Policy | POL-EDP-04, data classification and masking (OBL-015) |
| Traces to | Privacy law, and the risk of customer data being seen by the wrong people |
| Standard | Every production table is classified before access is granted. Columns tagged `pii` are masked outside the approved group |
| Procedure | Owner tags the table, steward checks it, platform team grants access |
| Control | CTL-A03-01, one masking policy at catalog level. See [05 Compliance by design](05-compliance-by-design.md#4-configuration-examples) |
| Measure | Masked sensitive columns / all sensitive columns. Target: 100% |
| Blind spot | It counts only tagged columns. Compare with automatic detection results to find untagged ones |
| Exception | Fraud team sees unmasked phone numbers for 60 days, with access logged and reviewed weekly |

---

## 6. Checklist

- [ ] Every policy has an owner, version and review date.
- [ ] Every policy traces to a law, contract or named risk.
- [ ] No internal rule is weaker than the law behind it.
- [ ] Every rule can be tested.
- [ ] Every rule has a control, or a gap plan.
- [ ] Every control supports at least one rule.
- [ ] Every exception has an owner, safeguard and end date.
- [ ] People affected have been trained, and it is recorded.

---

**Next:** [04 Compliance assurance](04-compliance-assurance.md)
