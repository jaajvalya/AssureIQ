# Compliance for the Enterprise Data Platform (EDP)

This guide answers two questions:

1. How do we work out what compliance means for our EDP? (Sections 2 and 3)
2. How do we measure whether we are keeping to it? (Sections 4 to 6)

This is the summary and the metrics reference. The [guide index](README.md) links to the detailed procedures.

> **About the figures.** Every "today" figure comes from the Attestra database on 26 December 2026, which holds **sample data**. The figures show how the calculations work. They are not Rheem's real compliance position.

---

## 1. The short answer

**You derive compliance by working from the law down to the data:**

```mermaid
flowchart LR
    A[Obligation<br/>what a law, contract<br/>or policy requires] --> B[Scope<br/>which data and<br/>systems it covers]
    B --> C[Control<br/>what we do to<br/>meet it]
    C --> D[Measure<br/>a number that shows<br/>the control works]
    D --> E[Evidence<br/>proof an auditor<br/>can check]
    E --> F[Adherence<br/>is the obligation<br/>being met?]
```

**You get adherence by working back up the same chain.** An obligation is met only when its controls work, and a control works only when current evidence proves it.

The headline metric should be:

> **Obligation adherence = obligations on track / obligations that apply to you**

In the sample data this is **6 of 16 (37.5%)**.

---

## 2. How to derive compliance for the EDP

### Step 1. List what applies to you

Start with four sources: laws, contracts, standards you chose to follow, and internal policies. For each one, record who confirmed that it applies and why. Legal or Regulatory Affairs should make that decision, not the data team.

Attestra's sample register has 16 obligations:

| Theme | Obligations | Applies when |
|---|---|---|
| Customer privacy | CCPA / CPRA (OBL-007) | You hold data about California residents |
| Customer privacy | GDPR (OBL-001 to OBL-004) | You process personal data about people in the EU/EEA. Confirm with Legal |
| Product efficiency | DOE testing and certification, 10 CFR 429 and 430 (OBL-008) | You sell covered water heaters in the US |
| Product safety | CPSC Section 15(b) (OBL-014) | You sell consumer products in the US |
| Refrigerants | EPA AIM Act HFC limits (OBL-016) | You make air conditioning or heat pump products |
| AI | EU AI Act (OBL-005, OBL-006) | You place or use high-risk AI in the EU. Confirm with Legal |
| Voluntary standards | ISO/IEC 42001, NIST AI RMF and CSF, COSO, ISO/IEC 38505-1 (OBL-009 to OBL-012) | You choose to follow them |
| Contracts | Cloud data processing agreement (OBL-013) | The contract is in force |
| Internal policy | Data classification and masking (OBL-015) | Always |

### Step 2. Decide which data each one covers

A law applies to certain data, not to the whole platform. Tag each table so you can answer these questions:

| Question | Suggested tag | Why it matters |
|---|---|---|
| How sensitive is it? | `classification` | Decides masking and access |
| Whose data is it? | `data_domain`, `data_owner` | Someone must be accountable |
| Why do we hold it? | `purpose` | Privacy laws limit reuse |
| How long may we keep it? | `retention_days` | Deletion rules |
| Is it used in a regulatory filing or for AI? | `critical_use` | Stricter quality and lineage checks |

### Step 3. Turn each obligation into testable requirements

Rewrite legal text as statements that are either true or false for a given table, pipeline or user.

- Not testable: "Personal data is stored no longer than necessary."
- Testable: "Every table tagged as personal data has a retention period, and holds no records older than that period unless there is a legal hold."

### Step 4. Assign a control to each requirement

Use one control for many obligations where you can. For example, masking (CTL-A03-01) supports both GDPR security and the internal classification policy. Record whether the control covers the obligation **fully** or **partly**.

An obligation with no control is a gap. The sample data has one: the EPA refrigerant limits (OBL-016).

### Step 5. Define the measure and target

For each control, write down the formula, data source, target, how often it runs and who owns it. Agree the target before you see the result.

### Step 6. Collect evidence automatically

Evidence should be a dated output from the system itself, such as a query result or a job log, not a screenshot. Give it an expiry date so that old proof stops counting.

### Step 7. Decide the status, and fix what fails

Apply the rules in section 4.2. Every failure needs an owner, a due date and a retest by someone other than the person who fixed it.

### Worked example: keeping customer data too long

| Step | Result |
|---|---|
| Obligation | GDPR storage limitation (OBL-004), used here as the retention baseline |
| Scope | Tables with personal data in the Homeowner & Warranty domain |
| Requirement | No personal data is kept past its retention period without a legal hold |
| Control | CTL-A07-01, automated retention and deletion |
| Measure | MSR-003: personal data tables past retention / all personal data tables |
| Target | 1% now, 0% in the end |
| Today | 2.2%, so the target is missed |
| Evidence | EVD-009, the deletion job log. It is out of date |
| Status | Control is deficient, so the obligation is **at risk** |
| Action | ISS-002: delete `legacy_rebate_leads_2021` or record a legal hold |

---

## 3. What must be in place in each EDP area

Attestra splits the platform into 10 areas with 45 elements in total. These are the main checks for each:

| Area | What must be true | Example measure |
|---|---|---|
| A01 Platform | Every asset is registered with an owner. Access follows the least needed | % of sensitive tables with access rules |
| A02 Architecture | Data stays in approved US regions. New designs are reviewed | % of personal data tables in approved regions |
| A03 Transformations | Sensitive columns are masked. Data is used only for its stated purpose | % of sensitive columns masked |
| A04 Pipelines | Bad data is stopped before it reaches a report | % of runs passing critical quality checks |
| A05 Data quality | AI training data is checked for bias and coverage | % of AI datasets with a current check |
| A06 Lineage | Published figures can be traced to their source | % of critical tables with full lineage |
| A07 Metadata | Data is classified, linked to a purpose and deleted on time | % of personal data tables past retention |
| A08 Business context | Key terms and purposes are defined | % of certified products linked to the glossary |
| A09 AI context | Assistants use approved sources and respect user access | Number of answers that exposed restricted content |
| A10 Data modeling | Breaking changes are blocked before release | Number of breaking changes that reached users |

---

## 4. The adherence metrics

### 4.1 Eight metrics to report

| # | Metric | Formula | Today (sample) | Suggested target |
|---|---|---|---|---|
| 1 | **Obligation adherence** (headline) | On-track obligations / obligations that apply | 6 of 16 (37.5%) | 95% or more |
| 2 | Regulatory adherence | On-track legal obligations / all legal obligations | 2 of 10 (20%) | 100% |
| 3 | Obligation coverage | Obligations with at least one control / obligations that apply | 15 of 16 (93.8%) | 100% |
| 4 | Control effectiveness | Controls tested as effective / all controls | 19 of 25 (76%) | 95% or more |
| 5 | Evidence currency | Controls with unexpired evidence / all controls | 7 of 25 (28%) | 95% or more |
| 6 | Measures on target | Measures meeting their target / all measures | 7 of 10 (70%) | 90% or more |
| 7 | Asset adherence | Assets passing every check that applies / all assets | 8 of 10 (80%) | 98% or more |
| 8 | Overdue issues | Open issues past their due date / all open issues | 1 of 6 (16.7%) | 0 |

Notes:

- The targets are starting points. Your compliance lead and Risk Council should approve them.
- **Coverage is not adherence.** Metric 3 only shows that a control exists. 12 of the 16 obligations have a control that covers them fully.
- Metric 6 uses the interim targets. Against the final targets, the result is 5 of 10.
- Metric 7 checks five things: registered, has an owner, classified, has access rules, and is within its retention period. The two failures are `legacy_rebate_leads_2021` and `unapproved_supplier_export_tmp`.
- Always show the count next to the percentage. "2 of 10" is clearer than "20%" when the numbers are small.

### 4.2 How to decide an obligation's status

An obligation takes the status of its weakest control. This is the rule Attestra uses now:

| Status | Rule | Today |
|---|---|---|
| **Gap** | No control is mapped to it | 1 |
| **At risk** | At least one control is deficient | 5 |
| **Watch** | No control is deficient, but at least one is only partly effective or untested | 4 |
| **On track** | Every control is effective | 6 |

**Recommended stricter rule.** Also move an obligation from on track to watch when:

- any of its controls has no current evidence, or
- its controls cover it only partly.

With the sample data, this changes the result from 6 of 16 to **0 of 16**, because 18 of the 25 controls have no current evidence. Auditors generally won't rely on a control without current proof, so collecting evidence is the most useful first improvement.

### 4.3 Exceptions

An approved exception does not make you compliant. It means someone accepted the risk until a set date. Report adherence without counting exceptions as passes, and show the number of open exceptions beside it (2 approved and 1 pending in the sample data).

### 4.4 Do not lead with the average score

Attestra's posture score averages the scores of the EDP areas. In the sample data it is **96%**, while only 37.5% of obligations are on track. The average hides serious failures because many small passes outweigh one legal breach. Use it to compare areas, not to claim compliance.

---

## 5. Getting the numbers from Databricks

The queries below use Unity Catalog and system tables. They follow the column names in the Microsoft documentation as of December 2026, but **they have not been run against your workspace**. Replace `prod` and the tag names with your own.

**Permissions matter.** These views show only what the person or service running the query may see. A job with too little access reports fewer tables and a better score than the truth. Compare the table count with a metastore admin's count before trusting a result. System tables must also be enabled by an account admin.

### 5.1 Ownership, classification and retention tags (A01, A07)

```sql
WITH scope AS (
  SELECT table_catalog, table_schema, table_name
  FROM system.information_schema.tables
  WHERE table_catalog = 'prod'
    AND table_schema <> 'information_schema'
    AND table_type IN ('MANAGED', 'EXTERNAL', 'STREAMING_TABLE', 'MATERIALIZED_VIEW')
),
tags AS (
  SELECT catalog_name, schema_name, table_name,
         MAX(CASE WHEN tag_name = 'data_owner'     THEN tag_value END) AS data_owner,
         MAX(CASE WHEN tag_name = 'classification' THEN tag_value END) AS classification,
         MAX(CASE WHEN tag_name = 'retention_days' THEN tag_value END) AS retention_days
  FROM system.information_schema.table_tags
  GROUP BY catalog_name, schema_name, table_name
)
SELECT
  COUNT(*)                            AS tables_in_scope,
  COUNT_IF(t.data_owner IS NOT NULL)     AS with_owner,
  COUNT_IF(t.classification IS NOT NULL) AS classified,
  COUNT_IF(t.retention_days IS NOT NULL) AS with_retention,
  ROUND(100.0 * COUNT_IF(t.data_owner IS NOT NULL
                     AND t.classification IS NOT NULL
                     AND t.retention_days IS NOT NULL) / NULLIF(COUNT(*), 0), 1) AS adherence_pct
FROM scope s
LEFT JOIN tags t
  ON  t.catalog_name = s.table_catalog
  AND t.schema_name  = s.table_schema
  AND t.table_name   = s.table_name;
```

The technical `table_owner` is always filled in, often with a service account. That is why this query checks a separate `data_owner` tag. If you set tags on a schema or catalog, check that they appear in `table_tags` for the tables below it.

### 5.2 Sensitive columns that are masked (A03)

This counts a column as protected if it has its own mask or matches a tag-based masking policy.

```sql
WITH sensitive AS (
  SELECT DISTINCT catalog_name, schema_name, table_name, column_name, tag_name, tag_value
  FROM system.information_schema.column_tags
  WHERE catalog_name = 'prod' AND tag_name = 'pii'
),
policies AS (
  SELECT catalog_name, schema_name, securable_name, tag.tag_key, tag.tag_value
  FROM system.information_schema.abac_policy_definitions
  LATERAL VIEW EXPLODE(governed_tags) g AS tag
  WHERE policy_type = 'COLUMN_MASK'
),
checked AS (
  SELECT s.catalog_name, s.schema_name, s.table_name, s.column_name,
         MAX(m.mask_name IS NOT NULL OR p.tag_key IS NOT NULL) AS protected
  FROM sensitive s
  LEFT JOIN system.information_schema.column_masks m
    ON  m.table_catalog = s.catalog_name
    AND m.table_schema  = s.schema_name
    AND m.table_name    = s.table_name
    AND m.column_name   = s.column_name
  LEFT JOIN policies p
    ON  p.tag_key = s.tag_name
    AND (p.tag_value      IS NULL OR p.tag_value      = s.tag_value)
    AND (p.catalog_name   IS NULL OR p.catalog_name   = s.catalog_name)
    AND (p.schema_name    IS NULL OR p.schema_name    = s.schema_name)
    AND (p.securable_name IS NULL OR p.securable_name = s.table_name)
  GROUP BY s.catalog_name, s.schema_name, s.table_name, s.column_name
)
SELECT COUNT(*)            AS sensitive_columns,
       COUNT_IF(protected) AS protected_columns,
       ROUND(100.0 * COUNT_IF(protected) / NULLIF(COUNT(*), 0), 1) AS adherence_pct
FROM checked;
```

Two limits:

- It does not check a policy's extra conditions or who is exempt from it. Test a sample by querying as a normal user, and use `SHOW EFFECTIVE POLICIES ON TABLE ...`.
- It finds only columns somebody tagged. Compare them with `system.data_classification.results`, which lists sensitive data that Databricks detected. A column found there but not tagged is a gap.

### 5.3 Pipeline runs that pass critical quality checks (A04)

When a rule uses `ON VIOLATION FAIL UPDATE`, Databricks stops the run and **does not record pass or fail counts**. A query that reads only those counts would miss the worst failures. This one therefore starts from every run, and passes a run only if it completed and no critical rule reported bad records.

It assumes your critical rule names start with `critical_`. List the pipelines in scope yourself, because a pipeline whose rules always stop the run may never appear in the counts.

```sql
WITH runs AS (
  SELECT workspace_id, pipeline_id, update_id, MAX(result_state) AS result_state
  FROM system.lakeflow.pipeline_update_timeline
  WHERE period_start_time >= current_timestamp() - INTERVAL 30 DAYS
    AND update_type <> 'VALIDATE'
    AND pipeline_id IN ('<pipeline-id-1>', '<pipeline-id-2>')
  GROUP BY workspace_id, pipeline_id, update_id
),
bad_records AS (
  SELECT workspace_id, pipeline_id, update_id, SUM(e.failed_records) AS failed
  FROM system.lakeflow.pipeline_events
  LATERAL VIEW EXPLODE(variant_get(details, '$.flow_progress.data_quality.expectations',
    'ARRAY<STRUCT<name:STRING,dataset:STRING,passed_records:BIGINT,failed_records:BIGINT>>')) x AS e
  WHERE event_type = 'flow_progress'
    AND event_time >= current_timestamp() - INTERVAL 30 DAYS
    AND e.name LIKE 'critical_%'
  GROUP BY workspace_id, pipeline_id, update_id
),
checked AS (
  SELECT r.result_state = 'COMPLETED' AND COALESCE(b.failed, 0) = 0 AS passed
  FROM runs r
  LEFT JOIN bad_records b USING (workspace_id, pipeline_id, update_id)
  WHERE r.result_state IN ('COMPLETED', 'FAILED')
)
SELECT COUNT(*) AS runs,
       COUNT_IF(passed) AS passed_runs,
       ROUND(100.0 * COUNT_IF(passed) / NULLIF(COUNT(*), 0), 1) AS adherence_pct
FROM checked;
```

A run that failed for another reason, such as a lost connection, also counts as not passed. Read the error before reporting it as a quality failure.

### 5.4 Critical tables with lineage (A06)

```sql
WITH critical AS (
  SELECT CONCAT_WS('.', catalog_name, schema_name, table_name) AS full_name
  FROM system.information_schema.table_tags
  WHERE catalog_name = 'prod' AND tag_name = 'critical_use'
  GROUP BY ALL
),
traced AS (
  SELECT DISTINCT target_table_full_name AS full_name
  FROM system.access.table_lineage
  WHERE event_date >= current_date() - INTERVAL 90 DAYS
    AND source_type IS NOT NULL
    AND target_table_full_name IS NOT NULL
)
SELECT COUNT(*) AS critical_tables,
       COUNT(t.full_name) AS with_upstream_lineage,
       ROUND(100.0 * COUNT(t.full_name) / NULLIF(COUNT(*), 0), 1) AS adherence_pct
FROM critical c
LEFT JOIN traced t USING (full_name);
```

This shows that a table has at least one recorded source, not that the whole path back to the origin is complete. Databricks also cannot record lineage in every case, so review the misses by hand.

### 5.5 What a query cannot tell you

| Need | Where it comes from |
|---|---|
| Data past its retention period | Your deletion job. It must log the oldest record date for each table, because Unity Catalog does not hold it |
| Time to remove a leaver's access | HR leaving date compared with the Microsoft Entra ID sign-in block |
| Breach reported within 72 hours | Incident register timestamps |
| Whether a law applies | Legal |
| Whether a control is well designed | Compliance review and Internal Audit |

### 5.6 Keep every result

Run the queries as a daily or weekly job and add the results to one table. This gives you a trend and the evidence behind it.

```sql
CREATE TABLE IF NOT EXISTS prod.compliance.measure_results (
  measure_id   STRING,
  control_id   STRING,
  measured_at  TIMESTAMP,
  passed_count BIGINT,
  total_count  BIGINT,
  value        DOUBLE,
  target       DOUBLE,
  job_run_id   STRING
);
```

Allow only the job to write to this table, and nobody to change or delete rows.

---

## 6. What Attestra does today, and what is missing

| Part | Today | Needed for real figures |
|---|---|---|
| Obligations, controls and mappings | Can be recorded and managed | Replace the sample records with your own, confirmed by Legal |
| Obligation status and control effectiveness | Calculated from the recorded control tests | Add the stricter evidence rule in section 4.2 |
| Databricks connector | Reads table names, types and owners. It is not set up yet | Also read tags, masks and policies |
| New tables from Databricks | Arrive as "Unclassified" with no access rules recorded | Set these from the tags. There is no screen for editing them yet, and a CSV upload adds separate assets instead of updating these |
| Measures (MSR-001 to MSR-010) | Stored sample values. **Recompute** only checks that the stored value is unchanged | Load results from `measure_results` |
| The 45 element scores and posture score | Stored sample values, not calculated | Calculate them from the measures |
| Evidence | Stored with a tamper check and an expiry date | Save each measure run as evidence for its control |

**Until the measures are connected, do not present the posture score or measure values as actual results.**

---

## 7. Suggested order of work

1. **Confirm the scope.** Legal confirms which of the 16 obligations apply. Assign an owner to each.
2. **Agree the tags** in section 2 and apply them to one domain first. Homeowner & Warranty is a good choice because it holds the most personal data.
3. **Close the known gap.** Design a control for the EPA refrigerant obligation (OBL-016).
4. **Run the queries** in section 5 for that domain. Check the results by hand before anyone relies on them.
5. **Connect the results to Attestra** so that measures, evidence and status update on their own.
6. **Set the baseline and approve targets** with the Risk Council.
7. **Extend to the other domains**, then ask Internal Audit to test a sample.

### Who does what

| Role | Responsibility |
|---|---|
| Legal and Regulatory Affairs | Decide which laws apply and what they require |
| Compliance lead | Owns the obligations, targets and adherence report |
| Data owners | Run the controls and fix failures |
| Platform team | Builds the tags, policies, queries and jobs |
| Internal Audit | Checks independently that the figures are right |

### How often to report

| Audience | Frequency | Show |
|---|---|---|
| Data owners and platform team | Daily | Failed checks and overdue issues in their area |
| Compliance lead | Weekly | All eight metrics, with changes since last week |
| Risk Council and executives | Monthly | Metrics 1, 2 and 8, plus every at-risk obligation by name |
| Board | Quarterly | Metrics 1 and 2, the trend, and accepted exceptions |

---

## References

In this repository:

- [Compliance coverage](../docs/coverage/03-compliance-coverage.md)
- [Privacy coverage](../docs/coverage/05-privacy-coverage.md)
- [Governance coverage](../docs/coverage/01-governance-coverage.md)

Azure Databricks documentation:

- [System tables](https://learn.microsoft.com/en-us/azure/databricks/admin/system-tables/)
- [Table tags](https://learn.microsoft.com/en-us/azure/databricks/sql/language-manual/information-schema/table_tags) and [column tags](https://learn.microsoft.com/en-us/azure/databricks/sql/language-manual/information-schema/column_tags)
- [Column masks](https://learn.microsoft.com/en-us/azure/databricks/sql/language-manual/information-schema/column_masks) and [tag-based policies](https://learn.microsoft.com/en-us/azure/databricks/data-governance/unity-catalog/abac/policies)
- [Pipeline events](https://learn.microsoft.com/en-us/azure/databricks/admin/system-tables/pipeline-events)
- [Lineage tables](https://learn.microsoft.com/en-us/azure/databricks/admin/system-tables/lineage)
- [Data classification results](https://learn.microsoft.com/en-us/azure/databricks/admin/system-tables/data-classification)

This guide supports planning. It is not legal advice.
