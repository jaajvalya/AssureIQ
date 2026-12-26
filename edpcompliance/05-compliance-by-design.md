# 05. Compliance by Design

How to set up and configure controls so that the compliant way is the normal way to work on the EDP.

---

## 1. What it means

**Compliance by design:** requirements are agreed before anything is built, controls are part of the platform, and non-compliant work cannot reach production.

| Added afterwards | By design |
|---|---|
| Someone reviews access every quarter | Access follows the data's tags automatically |
| A report lists unmasked columns | Tagged columns are masked from the moment they exist |
| Old data is deleted when someone remembers | Every table has a retention period before it goes live |
| Auditors ask for proof | Proof is saved every time the control runs |

Privacy laws may require this approach. GDPR Article 25 is an example, where GDPR applies. ISO 31700-1 describes it for consumer products.

### Seven design rules

1. **Safe by default.** New tables, users and AI tools start with the least access.
2. **Collect less.** Data you don't hold can't be leaked or kept too long.
3. **One rule, applied from the top.** Set policies on a catalog, not table by table.
4. **Rules as code.** Keep them in version control, reviewed and tested like software.
5. **Block when certain, warn when unsure.** False blocks teach people to go around the control.
6. **Decide how it fails.** For personal data, if the check can't run, refuse access. Agree this in advance.
7. **Evidence is a by-product.** If proof takes extra work, it will be missing when you need it.

---

## 2. Setting up a control, step by step

```mermaid
flowchart TD
    A[Step 1<br/>Requirement] --> B[Step 2<br/>Choose the type]
    B --> C[Step 3<br/>Write the control sheet]
    C --> D[Step 4<br/>Approve the design]
    D --> E[Step 5<br/>Build in development]
    E --> F[Step 6<br/>Test pass, fail and bypass]
    F --> G{Works?}
    G -- No --> E
    G -- Yes --> H[Step 7<br/>Run in warn mode]
    H --> I{Acceptable<br/>false alarms?}
    I -- No --> E
    I -- Yes --> J[Step 8<br/>Switch to block]
    J --> K[Step 9<br/>Measure and maintain]
```

### Step 1. Start from the requirement

Use the testable statement from [02](02-external-compliance.md) or [03](03-internal-compliance.md). If you can't say what a failure looks like, the requirement isn't ready.

### Step 2. Choose the type

| Type | Use when | EDP example |
|---|---|---|
| **Preventive** | A mistake causes harm at once or can't be undone | Masking, access rules, blocking a bad release |
| **Detective** | You can't block safely, or need to catch what slipped through | Daily check for untagged sensitive data |
| **Corrective** | The fix can be automatic and safe | Remove expired access |
| **Directive** | It depends on people's judgement | Review board, training |

For high risks, pair a preventive control with a detective one.

Then choose automation:

| Level | Use when |
|---|---|
| Automatic | The rule is clear, frequent, and the data is available |
| Partly automatic | A system gathers facts and a person decides |
| Manual | It needs judgement, or happens rarely |

### Step 3. Write the control sheet

One page per control. See the [template](08-templates.md#3-control-sheet). The fields people most often leave out are **what happens when it fails**, **who gets the alert**, and **what it doesn't cover**.

### Step 4. Approve the design

- The owner confirms they can run it.
- Compliance confirms it meets the requirement.
- Security and platform teams confirm it is workable.
- For new uses of personal data or AI, complete the privacy or AI assessment **before** building.

The requester and approver must be different people.

### Step 5. Build in development

Write the rule in code, store it in version control, and use test data rather than real customer data.

### Step 6. Test three ways

| Test | Question | Masking example |
|---|---|---|
| **Pass** | Does normal work continue? | An approved user sees real values |
| **Fail** | Does it catch the problem? | An ordinary user sees `***` |
| **Bypass** | Can someone get around it? | Try a copy, a view, an export, a service account and an AI assistant |

Bypass is the test most often skipped, and it usually finds the real gaps.

### Step 7. Run in warn mode

Record what would have been blocked, without blocking it. Review the alerts with the affected teams, then fix false alarms and existing problems. Set an end date, so that warn mode doesn't become permanent.

If data is exposed now, skip this step and block immediately.

### Step 8. Switch to block

Tell people the date, how to get help, and how to request an exception. Have an emergency route that needs a second person, is logged, ends by itself, and is reviewed afterwards.

### Step 9. Measure and maintain

Add the measure from [06](06-compliance-measurement.md). Review the control when the law, data, platform or team changes. Changing a control goes through the same steps as creating one.

---

## 3. Gates in the delivery process

Each gate has a clear question, an owner, and a decision that is recorded.

| Gate | When | Question | Blocks if |
|---|---|---|---|
| **1. Idea** | Before funding | Does it use personal, regulated or safety data, or AI? | The question isn't answered |
| **2. Design** | Before building | Are owner, purpose, classification, region and retention agreed? | Any is missing |
| **3. Build** | Every code change | Do secret, schema, tag and quality checks pass? | Any critical check fails |
| **4. Release** | Before production | Are controls tested and approvals recorded? | A test or approval is missing |
| **5. Run** | Always | Is it still within the rules? | A run or access breaks a critical rule |
| **6. Change** | Every change | Who downstream is affected? | A breaking change has no plan |
| **7. Retire** | End of use | Is data deleted or kept for a stated reason? | Deletion proof is missing |

```mermaid
flowchart LR
    G1[1 Idea] --> G2[2 Design] --> G3[3 Build] --> G4[4 Release] --> G5[5 Run] --> G6[6 Change] --> G7[7 Retire]
    G6 -.-> G2
```

---

## 4. Configuration examples

Examples for Azure Databricks. Test them in development first. They have not been run on your workspace.

### 4.1 Required tags

Every production table needs these before anyone gets access:

| Tag | Values | Used by |
|---|---|---|
| `classification` | `public`, `internal`, `confidential`, `restricted` | Access and masking |
| `data_owner` | Team or role | Accountability |
| `data_domain` | For example, `homeowner_warranty` | Reporting |
| `purpose` | From the approved purpose list | Purpose checks |
| `retention_days` | Number | Deletion |
| `critical_use` | For example, `doe_certification` | Stricter quality and lineage checks |

Personal data columns also need a `pii` tag, with a value such as `email`, `phone` or `address`.

```sql
ALTER TABLE prod.warranty.registrations SET TAGS (
  'classification' = 'confidential',
  'data_owner'     = 'warranty_operations',
  'data_domain'    = 'homeowner_warranty',
  'purpose'        = 'warranty_service',
  'retention_days' = '2555'
);

ALTER TABLE prod.warranty.registrations
  ALTER COLUMN email SET TAGS ('pii' = 'email');
```

2,555 days is only an example. Legal and the data owner set the real period. Use governed tags, so that only approved values are accepted and only approved people can assign them. Tag-based policies require them.

### 4.2 Mask personal data by tag

```sql
CREATE OR REPLACE FUNCTION prod.compliance.mask_text(value STRING)
RETURNS STRING
RETURN '***';

CREATE OR REPLACE POLICY mask_contact_details
ON CATALOG prod
COMMENT 'CTL-A03-01: mask email and phone outside the approved group'
COLUMN MASK prod.compliance.mask_text
TO `account users` EXCEPT `pii_approved_readers`
FOR TABLES
MATCH COLUMNS has_tag_value('pii', 'email') OR has_tag_value('pii', 'phone') AS contact
ON COLUMN contact;
```

- This works for text columns. Dates and numbers need their own function that returns the same type.
- The exempt group is the weak point. Keep it small and review it each quarter.
- Check pipelines and service accounts too. A masked value written to a new table stays masked for everyone.

Check the result with `SHOW EFFECTIVE POLICIES ON TABLE prod.warranty.registrations;` and by querying as an ordinary user.

### 4.3 Stop bad certification data

```sql
CREATE OR REFRESH MATERIALIZED VIEW doe_efficiency_cert_gold (
  CONSTRAINT critical_model_present EXPECT (model_number IS NOT NULL) ON VIOLATION FAIL UPDATE,
  CONSTRAINT critical_uef_valid     EXPECT (uef > 0)                  ON VIOLATION FAIL UPDATE,
  CONSTRAINT critical_test_dated    EXPECT (test_date <= current_date()) ON VIOLATION FAIL UPDATE,
  CONSTRAINT lab_name_present       EXPECT (lab_name IS NOT NULL)
)
AS SELECT * FROM prod.efficiency.lab_results_silver;
```

- The first three stop the run. The last only records a warning.
- Name critical rules `critical_...` so they can be counted.
- When a rule stops a run, no pass or fail counts are recorded. Count failed runs as well. The query in [EDP compliance, section 5.3](edp-compliance.md#53-pipeline-runs-that-pass-critical-quality-checks-a04) does this.

### 4.4 Check every code change

Run these on each pull request, and require them to pass before merging:

| Check | Blocks when |
|---|---|
| Secret scan | A password, key or token is found |
| Schema check | A column is removed or changes type, and others depend on it |
| Tag check | A new table lacks required tags, or a personal data column has no `pii` tag |
| Quality rules check | A `critical_use` table has no critical rules |
| Second reviewer | The author is the only approver |

Deploy to production only through the pipeline. If people can change production by hand, every other gate can be bypassed.

### 4.5 Retention and deletion

1. Read `retention_days` from the tags.
2. Skip anything under a legal hold.
3. Delete expired records, including copies in other tables.
4. Confirm old file versions are removed too. In Delta tables, deleted rows stay in older files until `VACUUM` removes them.
5. Log the table, rule, number of rows and oldest remaining date. Don't log the deleted personal data.
6. Raise an issue if a table is missed.

---

## 5. Worked example: new smart water heater data

A team wants energy-use data from connected water heaters to predict failures.

| Gate | Result |
|---|---|
| 1. Idea | Uses customer and device data, and AI. Flagged for Legal and the AI review board |
| 2. Design | Purpose: failure prediction. Owner: Connected Products. Region: US. Home address isn't needed, so it isn't collected. A privacy risk assessment is done first if Legal says it is required |
| 3. Build | Tags, masking and quality rules in code. Schema check passes |
| 4. Release | Fail and bypass tests pass. Bias check covers climate zones and product lines |
| 5. Run | Daily checks for tags, masking and quality |
| 6. Change | Marketing asks to use the data for offers. Blocked, because it is a new purpose. Returns to gate 2 |
| 7. Retire | When a home is sold, the previous owner's link to the device is removed |

---

## 6. Checklist for go-live

- [ ] Requirement and legal source are recorded.
- [ ] Owner has accepted the control.
- [ ] Design is approved by someone other than its author.
- [ ] Privacy or AI assessment is complete, where needed.
- [ ] Pass, fail and bypass tests succeeded.
- [ ] Behaviour when the check can't run has been agreed.
- [ ] Alerts reach a named person or team.
- [ ] Evidence is saved automatically.
- [ ] Measure, target and frequency are set.
- [ ] Exception and emergency routes are defined.
- [ ] What the control doesn't cover is written down.

---

**Next:** [06 Compliance measurement](06-compliance-measurement.md)
