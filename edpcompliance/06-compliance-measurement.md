# 06. Compliance Measurement

How to measure compliance periodically and on request, using manual, automatic and scheduled checks.

The adherence formulas and Databricks queries are in [EDP compliance and metrics](edp-compliance.md). This file covers how to run the measuring.

---

## 1. Two separate choices

"Manual", "automatic" and "scheduled" describe different things. **How** a check is done and **when** it runs are separate choices:

| | Periodic (scheduled) | Ad hoc (on request) | Event-driven |
|---|---|---|---|
| **Automatic** | Daily masking query | Rerun the query before an audit | Block a bad pipeline run |
| **Partly automatic** | Quarterly access review from a system list | Check who opened one table | New AI use triggers a review |
| **Manual** | Yearly policy review | Interview after a complaint | Review after an incident |

### Which to choose

| Situation | How | When |
|---|---|---|
| Clear rule, system data, high volume | Automatic | Each event or daily |
| Clear rule, data changes slowly | Automatic | Weekly or monthly |
| Needs judgement | Partly automatic or manual | Monthly or quarterly |
| Happens rarely | Manual | On the event |
| Question from a regulator, auditor or executive | Reuse the scheduled check | Ad hoc |
| After a fix | Same check that failed | Ad hoc |

---

## 2. Define the measure first

Follow NIST SP 800-55. Fill in the [measure sheet](08-templates.md#4-measure-sheet) **before** you see any results.

| Decide | Example |
|---|---|
| Question | Are sensitive columns masked for ordinary users? |
| Formula | Masked sensitive columns / all sensitive columns x 100 |
| Scope | All tables in the `prod` catalog |
| Source | Unity Catalog tags and policies |
| Target, warning and fail levels | Target 100%, warning below 100%, fail below 98% |
| How and when | Automatic, daily at 06:00 |
| Owner | Platform team |
| Blind spots | Sensitive columns nobody tagged |

Three kinds of measures. Use a mix:

| Kind | Asks | Example |
|---|---|---|
| Implementation | Is it in place? | % of personal data tables with a retention period |
| Effectiveness | Does it work? | % of tables with no data past its retention period |
| Impact | Does it matter? | Privacy complaints, reportable incidents, audit findings |

Implementation alone is misleading. A table can have a retention tag and still hold old data.

---

## 3. Automatic and scheduled checks

```mermaid
flowchart LR
    A[Schedule starts] --> B[Query runs with<br/>its own account]
    B --> C{Run complete?}
    C -- No --> D[Alert: not measured]
    C -- Yes --> E[Save result<br/>and evidence]
    E --> F{On target?}
    F -- Yes --> G[Update dashboard]
    F -- No --> H[Open issue<br/>tell the owner]
    H --> I[Fix and rerun]
    I --> B
```

### Set up a scheduled check

1. Write the query and check its result by hand on a small area.
2. Run it with its own service account, with read access to everything in scope and write access only to the results table.
3. Compare the number of items checked with a list from another source. Too few items gives a false good score.
4. Schedule it.
5. Save each result to `measure_results`. The table is in [section 5.6](edp-compliance.md#56-keep-every-result).
6. Alert on failure, and also on **no result**.
7. Test the alert by causing a failure on purpose.
8. Review the query when the platform changes.

### Example schedule

```yaml
resources:
  jobs:
    compliance_daily_checks:
      name: compliance-daily-checks
      schedule:
        quartz_cron_expression: "0 0 6 * * ?"
        timezone_id: "America/New_York"
        pause_status: UNPAUSED
      email_notifications:
        on_failure:
          - compliance-alerts@example.com
      tasks:
        - task_key: masking_adherence
          sql_task:
            warehouse_id: ${var.warehouse_id}
            file:
              path: ../sql/masking_adherence.sql
              source: WORKSPACE
```

`on_failure` reports a job that **crashed**. It doesn't report a job that ran and found poor compliance. Add a SQL alert, or make the query raise an error, for that case. This example has not been deployed.

### Suggested schedule

| Check | Frequency | Control |
|---|---|---|
| Quality rules on critical pipelines | Every run | CTL-A04-01 |
| Breaking changes, secrets | Every code change | CTL-A10-01, A01-03 |
| Masking and access coverage | Daily | CTL-A03-01, A01-02 |
| Tables without owner or classification | Daily | CTL-A01-01 |
| Data past retention | Daily | CTL-A07-01 |
| Leavers who still have access | Daily | CTL-A01-02 |
| Certified figures match tests | Daily, and before each filing | CTL-A03-03 |
| Lineage of critical tables | Weekly | CTL-A06-01 |
| Expiring evidence, contracts and exceptions | Weekly | Assurance |
| Refrigerant limit for active models | Monthly | New control needed |

---

## 4. Manual checks

Use these where judgement is needed. Make them repeatable, so that two people would reach the same result.

### Procedure

1. **Prepare.** Get the control sheet, test steps, full list of items and the last result.
2. **Sample.** Choose at random using the [sample sizes](04-compliance-assurance.md#step-4-test-the-operation). Record how you chose.
3. **Test.** Follow the steps for each item. Record pass, fail or not applicable, with proof.
4. **Discuss.** Show failures to the owner to confirm the facts. Don't change a result without new evidence.
5. **Conclude.** Rate the control and explain why.
6. **Review.** A second person checks the work.
7. **Record.** Save the test sheet and evidence. Open issues for failures.

### Example: quarterly access review

| Step | Action |
|---|---|
| 1 | System lists everyone who can see unmasked personal data |
| 2 | Compare with the current employee list. Remove leavers now |
| 3 | Each manager marks every person **keep**, **reduce** or **remove**, with a reason |
| 4 | Compliance samples "keep" decisions and checks the reason |
| 5 | Platform team removes access within 5 working days |
| 6 | Run the list again to prove it was removed |

Watch for managers who approve everyone within minutes. That isn't a review.

---

## 5. Ad hoc checks

### When to run one

- A regulator, auditor, customer or executive asks.
- An incident, complaint or near miss.
- A new law, or a new reading of an existing one.
- Before a launch, filing or audit.
- After a fix.
- A scheduled result looks odd.

### Procedure

```mermaid
flowchart TD
    A[Request] --> B[Write down<br/>question, scope, deadline]
    B --> C{Legal matter?}
    C -- Yes --> D[Legal directs the work]
    C -- No --> E{Existing measure?}
    D --> E
    E -- Yes --> F[Rerun it]
    E -- No --> G[Write a new check<br/>second person reviews it]
    F --> H[Compare with the<br/>last scheduled result]
    G --> H
    H --> I[Answer with date,<br/>scope and limits]
    I --> J{Asked before?}
    J -- Yes --> K[Make it a<br/>scheduled check]
    J -- No --> L[File it]
```

Rules:

- **Use the same formula** as the scheduled measure. Two different answers to one question damage trust.
- **Agree the question first.** "Are we GDPR compliant?" can't be measured. "Does every EU customer table have a retention period?" can.
- **State the date and scope** in every answer.
- **Keep the result**, including when it is bad.
- **Preserve evidence** in an investigation. Pause deletion if Legal asks.
- **Asked twice? Schedule it.**

---

## 6. Judging the results

### Status of one measure

| Status | Meaning | Action |
|---|---|---|
| On target | Meets target | None |
| Warning | Below target, above fail level | Owner explains, with a date |
| Fail | Below fail level, or any legal breach | Open an issue now |
| **Not measured** | Check didn't run, or data is incomplete | Fix the check. Never show as on target or as zero |

### From measures to adherence

1. Measures and tests rate each **control**.
2. The weakest control sets the **obligation's** status.
3. **Adherence** is obligations on track / obligations that apply.

The rules are in [section 4 of the metrics guide](edp-compliance.md#4-the-adherence-metrics).

### Check that the number is right

Before publishing, ask:

- Is the total number of items about the same as last time? If not, why?
- Is every excluded item listed with a reason?
- Did a change in the formula cause the improvement? If so, mark it on the chart.
- Could someone else reproduce it?
- Are there legal breaches hidden inside a good percentage?

**Percentages can hide breaches.** 99.8% of 5,000 deletion requests completed on time still means 10 people whose rights were missed. For legal duties, show the number of failures beside the percentage.

---

## 7. What to report

| Audience | Frequency | Content |
|---|---|---|
| Control owners | Daily | Their failures and due dates |
| Compliance lead | Weekly | New failures, late fixes, checks that didn't run |
| Risk Council | Monthly | Adherence, at-risk obligations by name, exceptions, decisions needed |
| Board | Quarterly | Legal adherence, trend, main risks |
| Regulator or auditor | On request | Agreed scope, evidence, Legal's approval |

Start each report with what needs a decision, not with the charts.

---

## 8. What Attestra can do now

| Need | Today |
|---|---|
| Record a manual or automatic test | Yes. The person chooses the result. Attestra doesn't run the check |
| Save evidence for each test | Yes |
| Open an issue when a test fails | Yes, due in 7 days |
| Schedule tests or measures | **No.** Frequency is stored as text only |
| Schedule data collection | Yes, for connectors: hourly, every 6 hours or daily. A snapshot can be saved as evidence for a control |
| Calculate a measure from Databricks | **No.** **Recompute** only confirms that the saved number hasn't changed |
| Show "not measured" or "overdue test" | **No** |

[07](07-rollout-and-attestra-gaps.md) lists what to build.

---

## 9. Checklist

- [ ] Every key control has at least one effectiveness measure.
- [ ] Targets and fail levels were approved before the first result.
- [ ] Item counts are checked against another source.
- [ ] Missing results raise an alert.
- [ ] Alerts were tested with a real failure.
- [ ] Manual checks have written steps and a second reviewer.
- [ ] Ad hoc answers use the same formulas.
- [ ] Every result is kept, good or bad.
- [ ] Legal failures are shown as counts, not only percentages.

---

**Next:** [07 Rollout plan and Attestra gaps](07-rollout-and-attestra-gaps.md)
