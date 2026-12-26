# 08. Templates

Copy these into your own register or tool. Example entries are shown in *italics* and use sample data.

---

## 1. Applicability register

One row for each obligation, legal entity and role.

| Field | Example |
|---|---|
| Obligation ID and name | *OBL-007, CCPA / CPRA* |
| Category | *External: law* |
| Source and link | *California Civil Code 1798.100 onwards* |
| Legal entity | *Rheem Manufacturing Company* |
| Our role | *Business* |
| Location | *California, US* |
| Data, products and systems in scope | *Homeowner & Warranty tables* |
| Decision | *Applies / Does not apply / Adopted voluntarily / To be confirmed* |
| Reason, including thresholds and exemptions | *To be completed by Legal* |
| Key dates | *First risk assessment submission: 1 April 2028* |
| Decided by, and date | |
| Next review | |
| Person watching for changes | |

## 2. Requirement and control map

| Requirement ID | Obligation | Testable requirement | Control | Coverage | What is not covered | Gap owner | Gap date |
|---|---|---|---|---|---|---|---|
| *REQ-007-01* | *OBL-007* | *Data is used only for the purpose given at collection* | *CTL-A03-02* | *Full* | *None* | | |
| *REQ-007-02* | *OBL-007* | *Every valid deletion request is completed within the legal limit* | *None* | *Gap* | *Everything* | *To be assigned* | |

## 3. Control sheet

| Field | Your entry |
|---|---|
| Control ID and name | |
| Requirements supported | |
| Risk it reduces | |
| Type | Preventive / Detective / Corrective / Directive |
| Automation | Automatic / Partly automatic / Manual |
| Owner and deputy | |
| What it does, step by step | |
| Where it runs | |
| Frequency or trigger | |
| What counts as a failure | |
| What happens when it fails | |
| What happens when the check cannot run | |
| Who gets the alert | |
| Evidence, where it is kept, and for how long | |
| How to test it: pass, fail, bypass | |
| What it does not cover | |
| Designed by, approved by, date | |
| Next review | |

## 4. Measure sheet

| Field | Example |
|---|---|
| Measure ID and name | *MSR-003, homeowner data kept past its limit* |
| Control | *CTL-A07-01* |
| Question it answers | *Are we deleting personal data on time?* |
| Kind | *Effectiveness* |
| Formula | *Tables with data past retention / all personal data tables x 100* |
| Items included and excluded | *All personal data tables. Exclude legal holds and list them* |
| Source | *Deletion job log* |
| How and when | *Automatic, daily* |
| Target / warning / fail | *0% / above 0% / above 1%* |
| Owner | |
| Known blind spots | *Tables without a retention tag* |
| Targets approved by, date | |
| Formula version | |

## 5. Test record

| Field | Your entry |
|---|---|
| Control and period tested | |
| Tester, and confirmation that they do not own the control | |
| Design or operation test | |
| Method | Examine / Interview / Test |
| Total items, and how completeness was checked | |
| Sample size, and how it was chosen | |
| Result for each item, with evidence link | |
| Failures and causes | |
| Rating | Effective / Partly effective / Not effective / Not tested |
| Reviewed by, date | |
| Issues opened | |

## 6. Issue record

| Field | Your entry |
|---|---|
| What failed, and since when | |
| Requirement and obligation affected | |
| Records, people or products affected | |
| Must it be reported? Decided by Legal, with date and time | |
| Severity | |
| Immediate containment | |
| Root cause | |
| Fix, owner, due date | |
| Checked for the same problem elsewhere | |
| Retested by, date, evidence | |
| Closed by | |

## 7. Exception request

| Field | Your entry |
|---|---|
| Rule and control | |
| Is the rule required by law or contract? If yes, Legal's decision | |
| Exact scope: data, systems, people | |
| Reason, and why the rule cannot be followed now | |
| Risk while the exception is open | |
| Temporary safeguard | |
| End date, and plan to comply by then | |
| Requested by | |
| Approved by (must be a different person) | |

## 8. Law or policy change log

| Date found | Source | What changed | In force from | Affected obligations | Affected controls | Assessed by | Actions | Closed |
|---|---|---|---|---|---|---|---|---|
| *27 Dec 2026* | *Regulation (EU) 2026/1744* | *EU AI Act high-risk dates moved* | *27 Jul 2026* | *OBL-005, OBL-006* | *CTL-A05-01, A01-04 and others* | *To be assigned* | *Legal to confirm if it applies. Update dates* | |
| *27 Dec 2026* | *EPA final rule, May 2026* | *Installation deadline removed for pre-2025 equipment* | *27 Jul 2026* | *OBL-016* | *None yet* | *To be assigned* | *Design control. Confirm yearly report* | |

## 9. Ad hoc check request

| Field | Your entry |
|---|---|
| Requested by, date, deadline | |
| Exact question | |
| Scope and period | |
| Is Legal directing the work? | |
| Existing measure used, or reason for a new check | |
| Result, with date and limits | |
| Difference from the last scheduled result, and why | |
| Reviewed by | |
| Should this become a scheduled check? | |

## 10. Monthly adherence report

1. **Decisions needed** this month.
2. **Adherence:** obligations on track / obligations that apply. Show legal obligations separately.
3. **At-risk obligations**, by name, with owner and date.
4. **Legal failures**, as counts.
5. **Not measured:** checks that did not run, and why.
6. **Exceptions** open, new and expiring.
7. **Law changes** and their effect.
8. **Changes to formulas or scope** since last month.

---

**Back to:** [Guide index](README.md)
