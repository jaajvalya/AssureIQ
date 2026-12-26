# 02. External Compliance

How to find the laws, standards and contracts that apply to the EDP, and the controls each one needs.

> Legal and Regulatory Affairs decide what applies. Use this file to prepare for that decision, not to replace it.

---

## 1. Three sources

| Source | Binding? | Examples | If you fail |
|---|---|---|---|
| **Laws and regulations** | Yes | CCPA/CPRA, DOE efficiency rules, EPA refrigerant rules, CPSC safety reporting | Fines, recalls, sales bans, legal action |
| **Contracts** | Yes, between the parties | Cloud data processing agreement, retailer and utility agreements, supplier quality agreements | Damages, loss of the contract |
| **Industry standards** | Only if you commit to them, or a law or contract requires them | ISO/IEC 27001, ISO/IEC 42001, NIST CSF | Lost certification or customer trust |

Treat a public claim as binding. If your website says you follow a standard, regulators and customers can hold you to it.

---

## 2. Procedure

```mermaid
flowchart TD
    A[Step 1<br/>Describe the business<br/>and its data] --> B[Step 2<br/>Build the long list]
    B --> C[Step 3<br/>Ask the applicability questions]
    C --> D{Applies?}
    D -- Unsure --> E[Legal opinion<br/>treat as applying until answered]
    E --> D
    D -- No --> F[Record reason<br/>and review date]
    D -- Yes --> G[Step 4<br/>Record role, scope and dates]
    G --> H[Step 5<br/>Break into requirements]
    H --> I[Step 6<br/>Map to controls]
    I --> J{Covered?}
    J -- Fully --> K[Step 7<br/>Approve and publish]
    J -- Partly or no --> L[Gap plan<br/>owner and date]
    L --> K
    K --> M[Step 8<br/>Watch for changes]
    M --> C
```

### Step 1. Describe the business and its data

Obligations come from what you do, so write that down first. Follow the product from factory to end of life, because each event creates data and may bring in a different rule:

| Product event | Typical data | Rules to check |
|---|---|---|
| Manufacture and test | Test results, serial numbers, refrigerant type and charge | DOE, EPA, supplier contracts |
| Marketing and sale | Efficiency claims, leads, dealer records | Labelling and advertising rules, privacy, dealer contracts |
| Installation | Address, installer, commissioning readings | EPA (field-charged systems), local codes, privacy |
| Registration | Name, contact details, serial number | Privacy |
| Connected use | Temperature, energy use, faults, account and location | Privacy, connected-device security, AI rules |
| Utility programme enrolment | Energy use, participation, device control | Utility contracts, privacy |
| Maintenance and repair | Service history, technician notes | Privacy, contractor agreements, refrigerant handling |
| Warranty claim | Failure data, photos, payment details | Warranty law, CPSC if a hazard appears, privacy |
| Move, new owner or new contractor | Old and new owner on one device | Privacy: the old owner's data must not pass to the new one |
| Deactivation or abandonment | Dormant account, last-known data | Retention and deletion |

For each event, record the data, whose it is, where it is stored, who receives it, and why you need it.

### Step 2. Build the long list

Collect candidates from:

- Legal and Regulatory Affairs, including previous advice.
- The full contract list, not only the ones people remember.
- Regulator websites and official journals.
- Trade associations.
- Past audits, incidents, complaints and customer questionnaires.
- Any standard named in sales or marketing material.

### Step 3. Ask the applicability questions

| Question | Why it matters |
|---|---|
| **Where** are the customers, products, people and servers? | Most laws depend on location, often the customer's rather than yours |
| **Who** are we under this rule: manufacturer, importer, business, controller, processor, provider, deployer? | Duties depend on the role |
| **What** product, data or system is covered? | Decides which tables and pipelines are in scope |
| **How much**: revenue, units, number of people? | Many laws only apply above a threshold |
| **When** does it start, change or end? | Avoids working too early or too late |
| **Any exemption?** | Must be recorded with its legal basis |

Record one of four decisions: **applies**, **does not apply**, **adopted voluntarily**, or **to be confirmed**. Treat "to be confirmed" as applying until Legal answers.

### Step 4. Record role, scope and dates

Use the applicability register in [08 Templates](08-templates.md#1-applicability-register). Every row needs an approver and a review date.

### Step 5. Break it into requirements

Read the actual legal text, not a summary, and write each duty as a statement that is either true or false.

| Law says (in short) | Testable requirement |
|---|---|
| Certify efficiency based on tests | Every certified model has a test record, and the certified figure matches it |
| Report hazards quickly | Every potential hazard has a recorded "first known" time and a decision within 24 hours |
| Delete on request | Every valid deletion request is completed, including at service providers, within the legal time limit |
| Keep records | Supporting records exist for every report for the full retention period |

### Step 6. Map to controls

For each requirement:

1. Search the control library first. Reuse before creating.
2. Mark coverage as **full** or **partial**. If partial, write what is left uncovered.
3. If nothing fits, design a control using [05 Compliance by design](05-compliance-by-design.md).
4. For high-risk duties, use at least one preventive and one detective control.

### Step 7. Approve and publish

Legal approves the applicability decision. Compliance approves the mapping. The control owner accepts the work. Publish the register so teams can find it.

### Step 8. Watch for changes

1. Assign each source to a named person.
2. Check monthly, and subscribe to regulator updates.
3. For each change: log it, assess it within 10 working days (suggested), and list the affected controls.
4. Mark those controls as needing review until someone confirms or updates them.
5. Close the change only when the controls, measures and training are updated.

---

## 3. Starting register for Rheem

From Attestra's sample records, with 2026 law changes added.

### Laws and regulations

| Obligation | Applies if | What it asks of the EDP | Controls today | Coverage |
|---|---|---|---|---|
| **CCPA / CPRA** (OBL-007) | You meet the California business thresholds | Notice, access, correction, deletion, opt-out, use limited to purpose | CTL-A03-02 | **Partial.** Nothing covers handling the requests themselves |
| **DOE efficiency**, 10 CFR 429 and 430 (OBL-008) | You make or import covered water heaters for the US | Test data matches certification. Records kept until two years after you notify DOE that a model is discontinued | CTL-A03-03, A04-01, A06-01, A02-01, GOV-03, GOV-08 | Full |
| **EPA refrigerant limits**, 40 CFR 84 Subpart B (OBL-016) | You make or import AC or heat pump products using HFCs | Refrigerant within the limit, labels, yearly report, three-year records | **None** | **Gap** |
| **CPSC Section 15(b)** (OBL-014) | You sell consumer products in the US | Report within 24 hours of information that reasonably supports a hazard | CTL-A04-01, A06-01 | **Partial.** The reporting decision is manual |
| **GDPR** (OBL-001 to 004) | You handle personal data of people in the EU/EEA | Lawful use, security, 72-hour breach notice, records, retention | Several | Confirm it applies first |
| **EU AI Act** (OBL-005, 006) | You place high-risk AI on the EU market or use it there | Data quality, logging, documentation | Several | Confirm it applies first |

### Changes in 2026 to act on

| Change | What it means | Source |
|---|---|---|
| **EPA annual report** | Manufacturers and importers must report within 90 days of year end. The report for 2026 is due about **31 March 2027**, and OBL-016 has no control yet | [40 CFR 84.60](https://www.ecfr.gov/current/title-40/chapter-I/subchapter-C/part-84/subpart-B/section-84.60) |
| **EPA installation deadline removed** | From 27 July 2026, AC and heat pump equipment made or imported before 2025 may still be installed. The limit still applies to newer equipment. You need the manufacture or import date of each unit | [Final rule, May 2026](https://www.federalregister.gov/documents/2026/05/26/2026-10387/phasedown-of-hydrofluorocarbons-reconsideration-of-certain-regulatory-requirements-promulgated-under) |
| **EU AI Act high-risk dates moved** | Now 2 December 2027 for listed uses, and 2 August 2028 for AI built into regulated products. The sample records still show 2 August 2026 | [EU timeline](https://ai-act-service-desk.ec.europa.eu/en/ai-act/eu-ai-act-implementation-timeline) |
| **California risk assessments** | In force since 1 January 2026. Assess certain high-risk uses before starting. For uses that began before 2026, finish by 31 December 2027. First submission due 1 April 2028 | [California Privacy Protection Agency](https://privacy.ca.gov/businesses/quick-guides/risk-assessments/) |
| **California cybersecurity audits** | If you are covered and had over $100 million revenue in 2026, the first audit covers **1 January 2027 to 1 January 2028**, with the report due 1 April 2028. | [Regulation text, sections 7120 and 7121](https://cppa.ca.gov/regulations/pdf/ccpa_updates_cyber_risk_admt_appr_text.pdf) |
| **DOE 2029 standards** | New water heater standards apply to units made from 6 May 2029. Current standards apply until then | [Final rule, May 2024](https://www.federalregister.gov/documents/2024/05/06/2024-09209/energy-conservation-program-energy-conservation-standards-for-consumer-water-heaters) |

### Other candidates to ask Legal about

These are not in Attestra. They are prompts from general knowledge, and I have not checked their current status:

- Privacy and breach notification laws in other US states.
- California's security law for connected devices.
- FTC EnergyGuide labels and advertising rules.
- Warranty law (Magnuson-Moss).
- Canadian efficiency, refrigerant and privacy rules, if you sell there.
- The EU Cyber Resilience Act and Data Act, if you sell connected products there.

### Contracts and standards

| Obligation | Key terms | Controls today | Coverage |
|---|---|---|---|
| Cloud data processing agreement (OBL-013) | US data location, subprocessor limits, 24-hour breach notice | CTL-A02-01, GOV-05 | Full for location. Check that breach notice is tested |
| ISO/IEC 42001 (OBL-009) | AI data management, corrective action | CTL-A05-01, A09-01, GOV-07 | Full |
| NIST AI RMF and CSF (OBL-010) | Inventory, risk appetite, context | CTL-A01-01, A08-01, GOV-01, GOV-04 | Full |
| COSO (OBL-011) | Internal control, AI logging, leakage prevention | CTL-A01-02, A01-04, A09-01, A09-02, A10-01, GOV-08 | Full |
| ISO/IEC 38505-1 (OBL-012) | Accountability for data | CTL-A01-01, GOV-01 to 04, GOV-06 | Full |

"Coverage" repeats what is recorded in the sample data. Check it against the real contract or standard.

---

## 4. Worked example: the EPA refrigerant gap

| Step | Result |
|---|---|
| Applies? | Yes, if you make or import residential or light commercial AC or heat pumps that use HFCs. Regulatory Affairs to confirm |
| Role | Manufacturer or importer |
| Data in scope | Product master, refrigerant type, warming potential, charge size, manufacture and import dates, units made, sold and exported |
| Requirement 1 | Every model made or imported from 1 January 2025 uses a refrigerant within the limit for its product type |
| Requirement 2 | Every unit's label matches its refrigerant, manufacture date and charge |
| Requirement 3 | The yearly report matches production, import and sales records, and is submitted within 90 days |
| Requirement 4 | Supporting records, including who the products were sold to, are kept for at least three years |
| Preventive control | A new model cannot be released without an approved refrigerant and a warming potential within the limit |
| Detective control | A monthly check compares production and import records with the approved list |
| Measure | Models within the limit / models in scope. Target: 100% |
| Evidence | Monthly check result, label sample, submitted report and confirmation |
| Owner | Regulatory Affairs (requirement), Product Data (control) |

---

## 5. Checklist

- [ ] Every product event in Step 1 has been considered.
- [ ] Every contract with data, quality or notice terms is on the list.
- [ ] Every obligation has a decision, reason, approver and review date.
- [ ] "Does not apply" decisions are recorded with a reason.
- [ ] Every applicable obligation has testable requirements.
- [ ] Every requirement has a control or a gap plan with an owner and date.
- [ ] Partial coverage states what is missing.
- [ ] Every source has someone watching for changes.
- [ ] Every legal deadline is in a calendar with an early warning.

---

**Next:** [03 Internal compliance](03-internal-compliance.md)
