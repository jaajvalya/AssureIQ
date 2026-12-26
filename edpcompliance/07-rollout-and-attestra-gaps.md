# 07. Rollout Plan and Attestra Gaps

What to do first, and what Attestra needs before it can run this process with real data.

---

## 1. Start small

Prove the full cycle on **one domain and three obligations** before extending it. Suggested pilot: **Homeowner & Warranty**, because it holds the most personal data.

| Pilot obligation | Why |
|---|---|
| CCPA / CPRA (OBL-007) | A likely legal duty, with partial coverage today |
| Classification and masking policy (OBL-015) | Internal, and can be measured automatically |
| Cloud data processing agreement (OBL-013) | A contract, so all three rule sources are tested |

**Handle EPA refrigerants (OBL-016) separately and at once.** It has no control, and if it applies, the 2026 report is due about 31 March 2027. Ask Regulatory Affairs whether it is already handled outside the EDP.

---

## 2. Phases

Move on when the exit test passes, not when a date arrives.

| Phase | Main work | Exit test |
|---|---|---|
| **1. Set up** | Name the compliance lead and control owners. Approve this method. Choose the pilot | Every role has a named person |
| **2. Identify** | Legal decides on each obligation. Write requirements. Map controls | No pilot obligation is "to be confirmed" |
| **3. Build** | Tags, masking, retention, quality rules and code checks for the pilot | Pass, fail and bypass tests succeed |
| **4. Measure** | Daily checks, first manual tests, saved evidence | Results arrive for 30 days without gaps |
| **5. Baseline** | First real adherence figure. Approve targets | Risk Council accepts the figure and its limits |
| **6. Assure** | Internal Audit tests the pilot, including the measures | Audit can reproduce the numbers |
| **7. Extend** | Repeat for each domain | Every obligation that applies is measured |

**Expect the first real figure to be low.** The sample data shows 6 of 16 on track, and 0 of 16 if current evidence and full coverage are required. A low, honest baseline is more useful than a high one that audit later rejects.

### Decisions needed before starting

| Decision | Who |
|---|---|
| Who is accountable for EDP compliance? | Executive sponsor |
| Which laws apply, and in which role? | Legal |
| What risk level is acceptable? | Risk Council |
| Which tags and values are official? | Data governance council |
| May automatic checks block production work? | CIO and data owners |

---

## 3. How Attestra supports each stage

| Stage | Page in Attestra | Works today |
|---|---|---|
| Identify | Obligations Register | Add, amend, import by CSV, and filter |
| Categories | Compliance Config | 32 rules across External, Internal and Assurance |
| Map controls | Controls & Mapping | Mapping, coverage, unmapped obligations and unused controls |
| Build | Policy-as-Code & Gates | Rules can be tried out with sample input |
| Measure | Monitoring & Measures | Record tests, view measures |
| Evidence | Evidence Repository | Tamper check and expiry date |
| Audit | Process Flow, Audit Findings, Heatmap, Executive and Technology Reports | Audit stages, findings and reports |

---

## 4. Gaps to close

Found by reading the code on 27 December 2026. Nothing here has been changed yet.

### Fix first: the results could mislead

| # | Gap | Effect | Fix |
|---|---|---|---|
| 1 | Approving a control as second line also fills in the **owner's approval** if it is missing | One person can activate a control, while the record shows two approvals | Require each person to approve for themselves |
| 2 | A new control linked to an obligation when it is created is always marked **full** coverage | Coverage is overstated | Ask for full or partial, and the reason |
| 3 | Evidence **doesn't change to expired** when its date passes | Old proof can look valid | Work out the status from the date |
| 4 | Measures and the posture score are **stored numbers** | They are not real results | Load results from Databricks |
| 5 | Whoever records a test may be the **control's owner** | The test isn't independent | Block or flag it for separate tests |

### Build next: the process needs it

| # | Gap | Fix |
|---|---|---|
| 6 | No screen to record whether an obligation **applies**. 10 of 16 have a decision, all set by sample data | Applicability screen with decision, reason, approver and review date |
| 7 | 31 of the 32 **Compliance Config** rules have settings nothing uses. Only the risk appetite limit works | Connect settings to behaviour, or label them as reference only |
| 8 | Tests and measures **can't be scheduled**, and overdue tests aren't shown | Add due dates, alerts and a "not measured" status |
| 9 | The Databricks connector doesn't read **tags, masks or policies** | Extend it, or load `measure_results` |
| 10 | Policy rules run only inside Attestra. They **don't block anything in Databricks** | Enforce in Databricks, and send the results to Attestra |
| 11 | No controls for the **EPA rule, customer privacy requests, incident reporting or law changes** | Design them using files 02, 03 and 05 |

### Update the sample records

| Record | Change |
|---|---|
| OBL-005, OBL-006 (EU AI Act) | Show 2 December 2027 or 2 August 2028 for high-risk duties, not 2 August 2026. Legal should confirm which date applies |
| OBL-016 (EPA) | Add the July 2026 rule change, the yearly report and three-year record keeping |
| OBL-007 (CCPA) | Add risk assessment and cybersecurity audit duties |

---

## 5. Risks to the rollout

| Risk | Early sign | Response |
|---|---|---|
| Treated as an IT project | Legal and data owners miss meetings | Executive sponsor chairs the pilot |
| Too many controls | Owners can't explain theirs | Merge or retire duplicates |
| Tagging never finishes | Coverage stops rising | Block access to untagged new tables, then work through old ones by risk |
| Scores rise, risk doesn't | Good numbers, but auditors still find problems | Audit the measures themselves |
| Exceptions become normal | Repeated renewals | Report them to the Risk Council by name |

---

**Next:** [08 Templates](08-templates.md)
