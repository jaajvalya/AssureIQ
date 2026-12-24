"""A01-A10 Assets, Lineage DAG, GDPR Art. 30 RoPA & All 45 EDP Area Elements Seed Module."""

from __future__ import annotations

import sqlite3

from app.core.crypto import utc_offset_iso


def seed_assets_and_edp_areas(conn: sqlite3.Connection) -> None:
    ropa = [
        ("ROPA-001", "Product Registration & Warranty Service", "Warranty service, safety and recall notices", "Contract (warranty)", "Homeowners and contractors", "Name, Email, Phone, Address, Serial number", "Warranty, Customer Support", "US regions only", "7 years after registration", "ABAC, Dynamic Masking, AES-256", "AST-001, AST-002", "completed"),
        ("ROPA-002", "Connected Product Failure Prediction", "Predict component failures and plan service", "Consent (connected device terms)", "Owners of connected products", "Device ID, Usage, Temperature, Error codes", "Product Engineering, Field Service", "US regions only", "5 years", "Bias Gate, Lineage Provenance, 6m+ Logs", "AST-003, AST-004", "completed"),
        ("ROPA-003", "Field Service Assistant", "Find service manual answers for technicians (RAG)", "Legitimate interest", "Employees & anonymised service cases", "Pseudonymised service cases, Manuals", "Field Service via GenAI Gateway", "US regions only", "180 days prompt/output logs", "Access-Aware RAG, DLP Filter, Allowlist", "AST-006, AST-007", "completed"),
        ("ROPA-004", "Plant Quality Testing", "Product safety and quality checks", "Legitimate interest", "Plant employees (test operator ID)", "Operator ID, Test results, Serial number", "Quality, Product Safety", "US regions only", "6 years", "Masking, Dedicated Key, ABAC", "AST-008", "completed"),
    ]
    conn.executemany(
        """INSERT INTO ropa_activities (id, name, purposes, legal_basis, data_subject_categories, data_categories,
           recipients, transfers, retention_period, security_measures, linked_assets, dpia_status)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        ropa,
    )

    assets = [
        ("AST-001", "urn:pramaan:edp:table:prod.customer.product_registrations_raw", "product_registrations_raw", "Delta Table", "A01", "Homeowner & Warranty", "Priya Nair", "Ananya Rao", "PII, Confidential", "warranty_service, product_registration", 2555, 0, 0, "US-East", "raw", 1, 1, 98.4, 0, "ROPA-001"),
        ("AST-002", "urn:pramaan:edp:table:prod.customer.product_registrations_curated", "product_registrations_curated", "Delta Table", "A03", "Homeowner & Warranty", "Priya Nair", "Ananya Rao", "PII, Confidential", "warranty_service, recall_notification", 2555, 0, 0, "US-East", "curated", 1, 1, 99.6, 0, "ROPA-001"),
        ("AST-003", "urn:pramaan:edp:table:prod.ai_features.connected_device_features_gold", "connected_device_features_gold", "Feature Table", "A05", "Connected Water Heaters & HVAC", "Priya Nair", "David Kim", "PII, AI Training Data", "failure_prediction", 730, 0, 0, "US-East", "consumption", 1, 1, 97.2, 1, "ROPA-002"),
        ("AST-004", "urn:pramaan:edp:model:prod.ml.warranty_failure_xgb_v4", "warranty_failure_xgb_v4", "AI Model", "A09", "Connected Water Heaters & HVAC", "Priya Nair", "David Kim", "AI Model, Safety Review", "failure_prediction", 1825, 0, 0, "US-East", "consumption", 1, 1, 99.1, 1, "ROPA-002"),
        ("AST-005", "urn:pramaan:edp:table:prod.compliance.doe_efficiency_cert_gold", "doe_efficiency_cert_gold", "Curated Mart", "A04", "Efficiency & Refrigerant Compliance", "Elena Vance", "Liam O'Connor", "Confidential, DOE Certification", "regulatory_reporting, certification", 3650, 0, 0, "US-Central", "consumption", 1, 1, 99.9, 0, None),
        ("AST-006", "urn:pramaan:edp:index:prod.rag.service_manual_vector_idx", "service_manual_vector_idx", "Vector Index (RAG)", "A09", "Field Service & Contractors", "Priya Nair", "David Kim", "Internal, Governed Context", "service_knowledge_rag", 365, 0, 0, "US-Central", "consumption", 1, 1, 99.4, 1, "ROPA-003"),
        ("AST-007", "urn:pramaan:edp:endpoint:prod.genai.service_assistant_gw", "service_assistant_gw", "GenAI Gateway Endpoint", "A09", "Field Service & Contractors", "Priya Nair", "David Kim", "AI Gateway, Logged 180d+", "service_knowledge_rag", 180, 0, 0, "US-Central", "consumption", 1, 1, 99.7, 1, "ROPA-003"),
        ("AST-008", "urn:pramaan:edp:table:prod.quality.plant_quality_tests_curated", "plant_quality_tests_curated", "Delta Table", "A07", "Water Heater & HVAC Plants", "Priya Nair", "Ananya Rao", "Confidential, Product Safety", "quality_analytics", 2190, 0, 0, "US-Central", "curated", 1, 1, 99.2, 0, "ROPA-004"),
        ("AST-009", "urn:pramaan:edp:table:prod.marketing.legacy_rebate_leads_2021", "legacy_rebate_leads_2021", "Delta Table", "A07", "Homeowner & Warranty", "Priya Nair", "Ananya Rao", "PII, Overdue Retention", "marketing_legacy", 1095, 64, 0, "US-East", "raw", 1, 1, 91.5, 0, "ROPA-001"),
        ("AST-010", "urn:pramaan:edp:table:sandbox.adhoc.unapproved_supplier_export_tmp", "unapproved_supplier_export_tmp", "Staging Table", "A09", "Suppliers & Components", "Unassigned", "Unassigned", "Unclassified, Supplier Confidential", "none", 90, 14, 0, "US-Central", "raw", 0, 0, 74.0, 0, None),
    ]
    created_at = utc_offset_iso(days=-120)
    conn.executemany(
        """INSERT INTO assets (id, urn, name, asset_type, platform_area, domain, owner, steward,
           classification_tags, purpose_tags, retention_days, days_past_retention, legal_hold,
           residency, zone, registered, abac_protected, dq_score, ai_context_approved, ropa_id, created_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        [(*a, created_at) for a in assets],
    )

    edges = [
        ("AST-001", "AST-002", "PII Standardization + Masking View", "pipe_registrations_curated_daily"),
        ("AST-002", "AST-003", "Join Registrations to Device Telemetry", "pipe_device_features_hourly"),
        ("AST-003", "AST-004", "XGBoost Training & Scoring Pipeline", "pipe_warranty_failure_train"),
        ("AST-002", "AST-005", "Match Models & Serials to Certification Tests", "pipe_doe_efficiency_cert"),
        ("AST-002", "AST-006", "Anonymised Case Chunking & Embedding", "pipe_rag_vector_sync"),
        ("AST-006", "AST-007", "Entitlement-Filtered Semantic Retrieval", "svc_genai_gateway"),
    ]
    conn.executemany(
        "INSERT INTO lineage_edges (source_asset_id, target_asset_id, transformation, pipeline_name) VALUES (?, ?, ?, ?)",
        edges,
    )

    elements = [
        # A01 (6)
        ("ELM-A01-1", "A01", "Data Platform Management", "Platform asset inventory", "Every data & AI asset registered with owner and classification before use", "Catalog registration gate & discovery scans", "% assets registered with owner (98.6%); # unregistered found (1)", "Catalog extracts; scan results", "AI RMF GOVERN 1.6; ISO 38505-1", "compliant", 98.6),
        ("ELM-A01-2", "A01", "Data Platform Management", "Identity and access governance", "Least privilege, attribute-based access by classification, periodic review", "Catalog grants, ABAC policies, row/column filters", "% sensitive tables under ABAC (98.0%); leaver revoke 3.4h", "Grant snapshots; review records", "GDPR Art. 25, 32; COSO P11", "compliant", 98.0),
        ("ELM-A01-3", "A01", "Data Platform Management", "Encryption, key & secret management", "Data encrypted at rest/in transit; secrets in vault", "Platform config policies; secret scanning in CI/CD", "100% encrypted stores; 0 secrets in code", "Config scans", "GDPR Art. 32(1)(a)", "compliant", 100.0),
        ("ELM-A01-4", "A01", "Data Platform Management", "Environment segregation & change control", "Separate dev/test/prod; approved changes only", "Workspace bindings; CI/CD approvals", "100% prod changes via pipeline; 0 direct prod changes", "Change records; deployment logs", "COSO ICIF; AI RMF GOVERN 2.1", "compliant", 100.0),
        ("ELM-A01-5", "A01", "Data Platform Management", "Audit logging & retention", "All access and changes logged; retained >= 6 months for AI deployers", "Audit log system tables exported to SIEM; WORM retention", "100% workspaces with >=180d immutable logs", "Log config; retention reports", "EU AI Act Art. 12, 26(6)", "compliant", 100.0),
        ("ELM-A01-6", "A01", "Data Platform Management", "Resilience & availability", "Backup, restore testing, availability monitoring", "Backup policies; quarterly restore tests", "100% restore tests successful; RTO 1.8h", "Restore test reports", "GDPR Art. 32(1)(b)-(d)", "compliant", 99.5),
        # A02 (4)
        ("ELM-A02-1", "A02", "Data Architecture", "Architecture standards & reference patterns", "Approved zones (raw/curated/consumption), storage & sharing patterns", "Architecture review gate before new domains/products", "96% new data products passing architecture review", "Review records", "ISO 9001:2015; ISO 38505-1", "compliant", 96.0),
        ("ELM-A02-2", "A02", "Data Architecture", "Privacy & protection by design", "Minimisation and protection designed in; default-deny sharing", "Design checklist in architecture review; default-deny", "94% designs with privacy review; 0 post-release defects", "Design reviews; DPIA links", "GDPR Art. 25, 35", "compliant", 94.0),
        ("ELM-A02-3", "A02", "Data Architecture", "Data residency & transfer controls", "Personal data stays in permitted US regions", "Region policies (POL-006); sharing restrictions", "100% personal-data assets in permitted regions", "Location reports", "Contract terms; CCPA / CPRA", "compliant", 100.0),
        ("ELM-A02-4", "A02", "Data Architecture", "Data domain ownership", "Each domain/product has accountable owner and steward", "Mandatory owner metadata in catalog", "100% domains with accountable owner & steward", "Catalog metadata", "ISO 38505-1; AI RMF GOVERN 2.1", "compliant", 100.0),
        # A03 (4)
        ("ELM-A03-1", "A03", "Data Transformations", "Transformation logic under version control", "All transformation code versioned, peer-reviewed, tested", "CI/CD for pipelines; branch protection", "99.2% pipelines deployed from VCS; 1 escaped defect", "Repo history; PR reviews", "EU AI Act Art. 10(2)(c); COSO P13", "compliant", 99.2),
        ("ELM-A03-2", "A03", "Data Transformations", "Purpose limitation & minimisation in transforms", "Only needed attributes flow downstream; purpose tags respected", "Column-level policy checks (POL-002); purpose tags", "2 pipelines flagged for purpose mismatch (blocked)", "Policy check results", "GDPR Art. 5(1)(b)-(c)", "attention", 91.0),
        ("ELM-A03-3", "A03", "Data Transformations", "Pseudonymisation & masking transforms", "Sensitive fields transformed per classification tag", "Masking functions & ABAC policies (POL-001)", "100% sensitive columns masked in non-prod/consumption", "Tag-policy reports", "GDPR Art. 32(1)(a)", "compliant", 100.0),
        ("ELM-A03-4", "A03", "Data Transformations", "Reconciliation & integrity checks", "Totals and counts reconcile source to target within tolerance", "Automated reconciliation steps in pipelines", "99.94% runs reconciled within tolerance", "Reconciliation logs", "ISO 9001:2015", "compliant", 99.9),
        # A04 (5)
        ("ELM-A04-1", "A04", "Data Pipelines & Monitoring", "Pipeline registration & SLA definition", "Each pipeline has owner, schedule, SLA, criticality", "Orchestrator metadata required at deploy", "98% pipelines with owner and SLA", "Orchestrator config", "ISO 9001:2015; AI RMF GOVERN 1.5", "compliant", 98.0),
        ("ELM-A04-2", "A04", "Data Pipelines & Monitoring", "Quality gates in pipelines", "Records violating rules warned, dropped, or fail run per severity", "Lakeflow expectations (POL-003) at each layer", "96.4% rule pass rate (1 critical failure open: ISS-001)", "Event log metrics", "EU AI Act Art. 10(3)", "non_compliant", 84.0),
        ("ELM-A04-3", "A04", "Data Pipelines & Monitoring", "Operational monitoring & alerting", "Failures, delays, volume anomalies, drift routed to owners", "Observability stack; alert routing to ITSM", "97.5% alerts triaged within SLA; MTTR 1.4h", "Alert logs; tickets", "AI RMF MEASURE 2.4; COSO", "compliant", 97.5),
        ("ELM-A04-4", "A04", "Data Pipelines & Monitoring", "Incident & breach handling for data", "Data incidents classified; personal-data breaches notified <=72h", "Incident workflow with live 72h clock (M11)", "100% on-time notifications; 1 active breach clock (53.5h left)", "Incident records", "GDPR Art. 33; US state breach laws", "attention", 95.0),
        ("ELM-A04-5", "A04", "Data Pipelines & Monitoring", "Readiness for urgent requests", "Pipelines produce recall and safety data on demand", "Tested recall data runbooks", "92% urgent data requests delivered in target time", "Runbook test logs", "ISO 9001:2015", "compliant", 92.0),
        # A05 (4)
        ("ELM-A05-1", "A05", "Data Quality", "Data quality dimensions & rules catalog", "Rules for accuracy, completeness, timeliness, validity per CDE", "Rules stored in catalog; executed in pipelines & monitors", "94.5% critical data elements with active rules", "Rule catalog; results", "GDPR Art. 5(1)(d); ISO 9001:2015", "compliant", 94.5),
        ("ELM-A05-2", "A05", "Data Quality", "Representativeness & bias checks for AI datasets", "Training/validation/test data checked for representativeness & bias", "Dataset approval gate before AI training", "83.3% training datasets with current bias audit (ISS-003)", "Dataset approval records", "EU AI Act Art. 10(2)(f)-(h); MEASURE 2.11", "attention", 83.3),
        ("ELM-A05-3", "A05", "Data Quality", "Data quality monitoring & profiling", "Continuous table profiling with anomaly alerts", "Unity Catalog DQ monitors on curated tables", "MTTD DQ incident: 18 minutes", "Monitor results", "COSO P13", "compliant", 96.8),
        ("ELM-A05-4", "A05", "Data Quality", "Issue management & correction", "DQ issues logged, owned, fixed; personal data rectified promptly", "DQ issue workflow (M09)", "Median 2.4 days to resolve; 0 repeat critical issues", "Issue log", "GDPR Art. 5(1)(d)", "compliant", 95.0),
        # A06 (4)
        ("ELM-A06-1", "A06", "Lineage", "Automated end-to-end lineage capture", "Lineage captured source -> transforms -> reports, features & models", "OpenLineage / Unity Catalog lineage enabled on all compute", "95.3% critical assets with unbroken lineage", "Lineage graphs", "EU AI Act Art. 10(2)(b), 17(1)(f)", "compliant", 95.3),
        ("ELM-A06-2", "A06", "Lineage", "Provenance for third-party & training data", "Origin, licence and original purpose recorded at intake", "Dataset intake form linked to catalog", "96% external/training datasets with provenance record", "Intake records", "EU AI Act Art. 10(2)(b); Playbook GOVERN 4.2", "compliant", 96.0),
        ("ELM-A06-3", "A06", "Lineage", "Impact analysis for change", "Lineage queried to assess downstream impact before changes", "CI/CD change gate queries lineage API", "98% schema changes with lineage impact report", "Change records", "COSO P9; ERM P15", "compliant", 98.0),
        ("ELM-A06-4", "A06", "Lineage", "Lineage for regulatory reporting & audit", "Trace reported figures and AI outputs back to authoritative sources", "Lineage export package for auditors", "100% audit trace requests answered from lineage", "Audit request logs", "ISO 9001:2015; EU AI Act Art. 12", "compliant", 100.0),
        # A07 (4)
        ("ELM-A07-1", "A07", "Metadata Management", "Technical, business & operational metadata", "Schemas, owners, classifications, quality scores, usage captured", "Catalog as system of record; mandatory fields", "96.2% assets with mandatory metadata complete", "Catalog completeness report", "AI RMF GOVERN 1.6; EU AI Act Art. 11", "compliant", 96.2),
        ("ELM-A07-2", "A07", "Metadata Management", "Classification & tagging", "PII, Confidential and Product Safety tags applied automatically & reviewed", "Auto-classification scans; tag-driven policies", "98.8% columns scanned; 0.4% sample false-negative rate", "Classification results", "GDPR Art. 9, 32", "compliant", 98.8),
        ("ELM-A07-3", "A07", "Metadata Management", "Records of processing (RoPA) linkage", "Personal-data datasets linked to processing activities & purposes", "RoPA entries referenced in catalog", "93.5% personal-data assets linked to RoPA", "RoPA; catalog", "GDPR Art. 30", "attention", 93.5),
        ("ELM-A07-4", "A07", "Metadata Management", "Retention metadata & enforcement", "Retention period per asset; automated deletion executed", "Retention jobs driven by catalog metadata", "2.2% personal-data assets past retention (ISS-002)", "Deletion logs", "GDPR Art. 5(1)(e); EU AI Act Art. 17(1)(f)", "non_compliant", 79.0),
        # A08 (4)
        ("ELM-A08-1", "A08", "Business Context", "Business glossary & critical data elements", "Agreed business definitions linked to certified technical assets", "Glossary terms required on certified products", "92.0% certified products linked to glossary terms", "Glossary links", "AI RMF MAP 1.1, 1.3; COSO ERM P6", "compliant", 92.0),
        ("ELM-A08-2", "A08", "Business Context", "Purpose & legal basis registry", "Each personal-data use has documented purpose & lawful basis", "Purpose tags checked at access/request time (POL-002)", "14 unauthorized purpose requests blocked in 30d", "Purpose registry; access logs", "GDPR Art. 5(1)(a)-(b); CCPA / CPRA", "compliant", 96.5),
        ("ELM-A08-3", "A08", "Business Context", "Use-case & business value record", "Document why data/AI product exists, intended users, value, risk tier", "Intake record required before provisioning", "97% products with approved intake record", "Intake records", "AI RMF MAP 1.4, MAP 3.3", "compliant", 97.0),
        ("ELM-A08-4", "A08", "Business Context", "Assumptions about what data represents", "Documented assumptions and known limits of data per AI use", "Dataset documentation template (Datasheet)", "91% AI datasets with documented assumptions", "Datasheets", "EU AI Act Art. 10(2)(d), 10(4)", "compliant", 91.0),
        # A09 (6)
        ("ELM-A09-1", "A09", "Context Layer (AI / GenAI)", "Context layer scope & governance boundary", "Semantic/RAG context layer feeding AI/agents anchored to official AI & GenAI controls", "Context governance registry & gateway boundary", "100% enterprise RAG & agent context pipelines in scope", "Architecture scope register", "AI RMF MAP 4.1; COSO GenAI 2026", "compliant", 100.0),
        ("ELM-A09-2", "A09", "Context Layer (AI / GenAI)", "Governed context sources", "Only approved, classified, owned sources can feed retrieval/semantic layers", "Allowlist in context/retrieval service (POL-004)", "100% indexed sources approved; 3 unapproved blocked", "Index manifests", "AI RMF MAP 4.1; COSO GenAI", "compliant", 100.0),
        ("ELM-A09-3", "A09", "Context Layer (AI / GenAI)", "Access-aware retrieval", "Retrieval respects user entitlements (zero privilege escalation via AI)", "Query-time entitlement check; ABAC on vector indexes", "0 unauthorized retrievals in 120 red-team tests", "Test results; access logs", "GDPR Art. 32; OWASP LLM02/08/09:2026", "compliant", 100.0),
        ("ELM-A09-4", "A09", "Context Layer (AI / GenAI)", "Prompt, context & output logging", "Log prompts, retrieved context & outputs with masking & >=6m retention", "GenAI Gateway logging with PII masking", "100% GenAI apps logged; 99.6% interactions traceable", "Gateway logs", "COSO GenAI; EU AI Act Art. 12", "compliant", 99.6),
        ("ELM-A09-5", "A09", "Context Layer (AI / GenAI)", "Grounding & freshness", "Context indexes stay current and outputs grounded in approved sources", "Index freshness SLAs; groundedness evals", "0.94 groundedness score; 0% stale index sources", "Evaluation results", "AI RMF MAP 2.2, MEASURE 2.5; OWASP LLM07", "compliant", 96.0),
        ("ELM-A09-6", "A09", "Context Layer (AI / GenAI)", "Data leakage controls (Prompt/Output DLP)", "Prevent confidential data leaving via prompts or generated outputs", "DLP & output filters at GenAI gateway (POL-007)", "11 leakage events blocked; 0 missed in testing", "DLP logs", "COSO GenAI; OWASP LLM02:2026", "compliant", 99.0),
        # A10 (4)
        ("ELM-A10-1", "A10", "Data Modeling", "Modeling standards & review", "Conceptual, logical, physical models follow standards and are reviewed", "Model review gate in CI/CD for schema changes", "97.5% schema changes peer-reviewed", "Review records", "EU AI Act Art. 10(2)(a); ISO 9001:2015", "compliant", 97.5),
        ("ELM-A10-2", "A10", "Data Modeling", "Minimisation & sensitive-attribute design", "Models avoid unnecessary personal/special-category columns; isolate sensitive fields", "Schema linter for sensitive columns (POL-005)", "0 unjustified personal attributes promoted to prod", "Linter results", "GDPR Art. 5(1)(c), Art. 25", "compliant", 98.5),
        ("ELM-A10-3", "A10", "Data Modeling", "Schema contracts & change management", "Producer-consumer contracts; breaking changes blocked", "Contract checks in CI/CD pipeline (POL-005)", "0 breaking schema changes reaching consumers", "Contract test results", "COSO P9; AI RMF GOVERN 1.4", "compliant", 100.0),
        ("ELM-A10-4", "A10", "Data Modeling", "Model documentation linked to glossary & lineage", "Entities and attributes documented and linked in catalog", "Catalog integration", "94.0% entities documented & linked", "Catalog metadata", "EU AI Act Art. 11; AI RMF MEASURE 2.1", "compliant", 94.0),
    ]
    conn.executemany(
        """INSERT INTO edp_area_elements (id, area_code, area_name, element_name, enforce_summary, enforced_at,
           measure_summary, evidence_summary, anchor, status, score)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        elements,
    )
