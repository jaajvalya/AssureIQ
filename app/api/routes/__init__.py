"""Route Registry - Wires every domain route module into the enterprise HTTP Router."""

from __future__ import annotations

from app.api.router import Router
from app.api.routes.admin_routes import register_admin_routes
from app.api.routes.assurance_routes import register_assurance_routes
from app.api.routes.audit_routes import register_audit_routes
from app.api.routes.auth_routes import register_auth_routes
from app.api.routes.config_routes import register_config_routes
from app.api.routes.connector_routes import register_connector_routes
from app.api.routes.controls_routes import register_controls_routes
from app.api.routes.dashboard_routes import register_dashboard_routes
from app.api.routes.edp_areas_routes import register_edp_areas_routes
from app.api.routes.edp_governance_routes import register_edp_governance_routes
from app.api.routes.evidence_routes import register_evidence_routes
from app.api.routes.exceptions_routes import register_exceptions_routes
from app.api.routes.governance_routes import register_governance_routes
from app.api.routes.incidents_routes import register_incidents_routes
from app.api.routes.issues_routes import register_issues_routes
from app.api.routes.monitoring_routes import register_monitoring_routes
from app.api.routes.obligations_routes import register_obligations_routes
from app.api.routes.policies_routes import register_policies_routes
from app.api.routes.risks_routes import register_risks_routes
from app.api.routes.upload_routes import register_upload_routes


def build_api_router() -> Router:
    """Create and populate the complete Attestra REST API router."""
    router = Router()
    register_auth_routes(router)
    register_dashboard_routes(router)
    register_config_routes(router)
    register_connector_routes(router)
    register_upload_routes(router)
    register_admin_routes(router)
    register_obligations_routes(router)
    register_controls_routes(router)
    register_policies_routes(router)
    register_monitoring_routes(router)
    register_evidence_routes(router)
    register_exceptions_routes(router)
    register_issues_routes(router)
    register_risks_routes(router)
    register_incidents_routes(router)
    register_edp_areas_routes(router)
    register_edp_governance_routes(router)
    register_audit_routes(router)
    register_assurance_routes(router)
    register_governance_routes(router)
    return router
