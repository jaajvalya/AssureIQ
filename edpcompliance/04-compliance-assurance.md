# 04. Compliance Assurance

How to prove that external and internal controls work, using risk assessment, testing, evidence, audit and remediation.

---

## 1. Four levels of assurance

Confidence grows with independence. Use all four, and put the most independent effort where risk is highest.

| Level | Who | Example | Confidence |
|---|---|---|---|
| 1. Self-check | Control owner | Owner confirms the control ran | Low |
| 2. Automatic monitoring | System | Daily query of masked columns | Medium to high, if the query is right |
| 3. Second-line testing | Compliance or Security | Compliance retests a sample | High |
| 4. Independent audit | Internal Audit or an outside firm | Audit of the whole privacy process | Highest |

**Design and operation are separate questions.** First ask whether the control would work if followed (design). Only then ask whether it was followed all period (operation). Testing the operation of a badly designed control wastes effort.

---

## 2. Procedure

```mermaid
flowchart TD
    A[Step 1<br/>Assess compliance risk] --> B[Step 2<br/>Plan what to test]
    B --> C[Step 3<br/>Test the design]
    C --> D{Sound?}
    D -- No --> J
    D -- Yes --> E[Step 4<br/>Test the operation]
    E --> F[Step 5<br/>Keep evidence]
    F --> G[Step 6<br/>Rate the control]
    G --> H{Effective?}
    H -- Yes --> I[Step 8<br/>Independent audit]
    H -- No --> J[Step 7<br/>Fix and retest]
    J --> C
    I --> K[Step 9<br/>Report and review]
    K --> A
```

### Step 1. Assess compliance risk

For each obligation, score 1 to 5 for:

- **Likelihood** of failing to meet it, before controls.
- **Impact**: fines, safety, customers, reputation, ability to sell.

Multiply them for the inherent score, then score again with controls in place for the residual score. If the residual score is above your risk appetite, act now. Attestra's sample appetite is 10 out of 25.

| Residual score | Priority | Testing |
|---|---|---|
| 15 to 25 | High | Automatic where possible, plus independent testing twice a year |
| 8 to 14 | Medium | Automatic or quarterly, plus yearly independent testing |
| 1 to 7 | Low | Yearly |

A legal duty stays mandatory even when its risk score is low. The score decides how often you test, not whether you comply.

### Step 2. Plan what to test

List each control with its priority, method, tester, period, sample and due date. The tester must not own or run the control.

### Step 3. Test the design

Walk one real item through the control from start to finish, then ask:

- Does it address the whole requirement?
- Can people get around it?
- Does it act early enough?
- What happens when the system behind it is down?
- Does the owner have the skills, access and time?

### Step 4. Test the operation

NIST SP 800-53A gives three methods:

| Method | What you do | Example |
|---|---|---|
| **Examine** | Read records, settings and logs | Read the masking policy and its change history |
| **Interview** | Ask the people who run it | Ask how unmasked access is requested |
| **Test** | Try it | Query a masked column as an ordinary user |

An interview alone never proves a control works. Combine it with one of the others.

**How many to test.** For automatic controls, test each distinct rule or scenario once and check that changes to it are controlled. For manual controls, sample by how often they run:

| Control runs | Items in a year | Lower risk | Moderate risk | Higher risk |
|---|---|---|---|---|
| Yearly | 1 | 1 | 1 | 1 |
| Quarterly | 4 | 2 | 2 | 2 |
| Monthly | 12 | 2 | 3 | 4 |
| Weekly | 52 | 5 | 7 | 9 |
| Daily or many times a day | 250 or more | 25 | 40 | 60 |

These sizes come from the AICPA's [control sampling guidance](https://viewpoint.pwc.com/dt/us/en/aicpav2/aag-gas/aag-gas/aag-gas13_appB/aag-gas13_performing_control_sampling_appB/aag-gas13_steps_to_control_sampling_appB/aag-gas13-step-2-design-appB-d1e4.html) for government audits and assume no failures are expected. Agree yours with Internal Audit. Choose items at random from a complete list, and check that the list is complete first.

If you find a failure, don't just test more items until the rate looks better. Find out why it happened and whether it affects others.

### Step 5. Keep evidence

Good evidence is:

| Quality | Test |
|---|---|
| **Relevant** | It proves this requirement, not something nearby |
| **Complete** | It covers the whole population and period |
| **Original** | It comes straight from the system, not a retyped summary |
| **Dated** | It shows when, and for what period |
| **Repeatable** | Someone else would get the same result |
| **Protected** | It cannot be changed without being noticed |

Record the query or steps, who or what ran it, the time, the scope and the result. Suggested validity:

| Evidence | Valid for |
|---|---|
| Daily automatic result | 7 days |
| Monthly check | 45 days |
| Quarterly review | 100 days |
| Yearly policy review or certificate | 13 months |

Validity is when proof stops counting as current. Retention is how long you keep it, and is usually years. Laws may set the retention period: three years for EPA refrigerant records, for example.

Collect as little personal data as possible. Counts and IDs are usually enough.

### Step 6. Rate the control

| Rating | Meaning |
|---|---|
| **Effective** | Design sound, no significant failures, evidence current |
| **Partly effective** | Works, with limited failures or partial coverage |
| **Not effective** | Design flaw, repeated failure, or a failure that breaches a law |
| **Not tested** | No current result. Never report this as effective |

### Step 7. Fix and retest

1. Record what failed, since when, and what was affected.
2. **Ask Legal whether it must be reported.** Some deadlines start when you become aware, so do this before planning the fix.
3. Contain it: stop the job, remove the access.
4. Find the cause. "Human error" is rarely the real cause. Ask why the process allowed it.
5. Fix both this case and the cause.
6. Look for the same problem elsewhere.
7. Have someone else retest it.
8. Close it only with evidence of the retest.

| Severity | Example | Fix within (suggested) |
|---|---|---|
| Critical | Legal breach happening now, safety risk, exposed personal data | Contain the same day, fix within 7 days |
| High | Key control not working | 15 days |
| Medium | Partial failure with another control in place | 45 days |
| Low | Record-keeping weakness | 90 days |

Critical and high match the sample settings in Attestra. Legal deadlines override all of these.

### Step 8. Independent audit

| Stage | Internal Audit does |
|---|---|
| Plan | Choose audits by risk, agree scope and criteria |
| Fieldwork | Walk through, test, gather its own evidence |
| Findings | State the rule, what was found, cause, effect and recommendation |
| Report | Agree facts with the owner, then report to the Risk Council |
| Follow up | Check that actions were done and worked |

Audit may use automatic monitoring results, but must first test that the monitoring itself is right.

For outside audits and regulators, name one contact, log every request, and send only what was asked for after Legal has reviewed it. Attestra's audit pack collects obligations, controls, evidence and findings.

### Step 9. Report and review

At least yearly, leaders review adherence, failures, audits, law changes, resources and open risks, then record decisions. ISO 37301 (9.3) requires this management review.

---

## 3. Controls for assurance itself

Assurance needs its own controls. Otherwise nobody checks the checkers.

| Requirement | Control to have | In Attestra today |
|---|---|---|
| Every key control is tested on time | Overdue test alert | Not built |
| Testers are independent | Tester cannot be the owner | Not checked when a test is recorded |
| Failures become issues | A failed test creates an issue | Built, due in 7 days |
| A fix is retested by someone else | Closure needs a retest, evidence and a different person | Built |
| Evidence cannot be changed silently | Stored fingerprint and check | Built |
| Expired evidence stops counting | Status changes at expiry | Not built. Expiry is stored, but the status does not change |
| Auditors cannot change records | Read-only role | Built |
| Exceptions end on time | Automatic expiry | Built |
| Actions can be traced | Tamper-evident audit trail | Built |

---

## 4. Worked example: testing the quality gate

| Item | Detail |
|---|---|
| Control | CTL-A04-01, stop a run when a critical quality rule fails |
| Supports | DOE certification (OBL-008), CPSC reporting (OBL-014) |
| Risk | High. Wrong efficiency figures could be certified |
| Design test | Follow one test-lab file from arrival to the certification table. Check that critical fields all have rules |
| Operation test 1 | In a test environment, load a file with a missing efficiency value. Expect the run to stop and nothing to be published |
| Operation test 2 | List all production runs in the quarter. For each failed run, check that nothing was published until it was fixed |
| Operation test 3 | List all changes to the rules in the quarter. Check that each was approved |
| Evidence | Test run ID, run list, change list, comparison result |
| Pass | All three tests pass with no unexplained failure |
| Trap | When a rule stops a run, Databricks doesn't record pass or fail counts for it. Use the list of failed runs, not the counts alone |

---

## 5. Checklist

- [ ] Each obligation has a current risk score.
- [ ] The test plan covers every key control.
- [ ] Testers do not own the controls they test.
- [ ] Design is tested before operation.
- [ ] Samples come from a complete list and are chosen at random.
- [ ] Evidence is dated, original and protected.
- [ ] Untested controls are never shown as effective.
- [ ] Every failure was checked for a reporting duty.
- [ ] Issues close only after an independent retest.
- [ ] Internal Audit reports to the governing body, not to the teams it audits.

---

**Next:** [05 Compliance by design](05-compliance-by-design.md)
