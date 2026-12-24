"""Connector definitions plus the test and fetch functions for each external system."""

from __future__ import annotations

import base64
import re
from dataclasses import dataclass, field
from typing import Any, Callable
from urllib.parse import parse_qsl, quote, urlsplit

from app.connectors import http
from app.connectors.http import ConnectorError

MAX_PAGES = 200


@dataclass(frozen=True)
class SourceRecord:
    """One item read from an external system."""

    record_type: str
    external_id: str
    title: str
    status: str = ""
    owner: str = ""
    url: str = ""
    updated_at: str = ""
    data: dict[str, Any] = field(default_factory=dict)


@dataclass
class FetchResult:
    records: list[SourceRecord] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class Target:
    """Where to connect, resolved from saved settings and the token environment variable."""

    base_url: str
    settings: dict[str, str]
    token: str

    def items(self, key: str) -> list[str]:
        return [v.strip() for v in self.settings.get(key, "").split(",") if v.strip()]


@dataclass(frozen=True)
class SettingField:
    key: str
    label: str
    placeholder: str
    help: str = ""
    pattern: str = r".{1,500}"


@dataclass(frozen=True)
class ConnectorDefinition:
    id: str
    name: str
    purpose: str
    feeds: str
    url_placeholder: str
    url_pattern: str  # Limits where the token can be sent.
    token_env: str
    token_help: str
    fields: tuple[SettingField, ...]
    test: Callable[[Target], str]
    fetch: Callable[[Target], FetchResult]
    token_label: str = "Access token"


def _bearer(target: Target) -> dict[str, str]:
    return {"Authorization": f"Bearer {target.token}"}


def _basic(target: Target) -> dict[str, str]:
    raw = f"{target.settings.get('email', '')}:{target.token}".encode()
    return {"Authorization": f"Basic {base64.b64encode(raw).decode()}"}


def _too_many_pages(what: str) -> ConnectorError:
    return ConnectorError(f"Too many {what} to read in one sync. Narrow the scope and try again.")


# --- Azure Databricks (Unity Catalog) ---

def _databricks_pages(target: Target, path: str, key: str, params: dict[str, Any]) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    token = ""
    for _ in range(MAX_PAGES):
        page = http.get_json(
            f"{target.base_url}/api/2.1/unity-catalog/{path}", _bearer(target),
            {**params, **({"page_token": token} if token else {})},
        )
        items += page.get(key) or []
        token = page.get("next_page_token") or ""
        if not token:
            return items
    raise _too_many_pages(key)


def _databricks_test(target: Target) -> str:
    for catalog in target.items("catalogs"):
        http.get_json(f"{target.base_url}/api/2.1/unity-catalog/catalogs/{quote(catalog, safe='')}", _bearer(target))
    return f"Connected. Can read: {', '.join(target.items('catalogs'))}."


def _databricks_fetch(target: Target) -> FetchResult:
    result = FetchResult()
    for catalog in target.items("catalogs"):
        for schema in _databricks_pages(target, "schemas", "schemas", {"catalog_name": catalog}):
            if schema["name"] == "information_schema":
                continue
            tables = _databricks_pages(
                target, "tables", "tables",
                {"catalog_name": catalog, "schema_name": schema["name"], "omit_columns": "true", "max_results": 50},
            )
            for t in tables:
                full_name = t.get("full_name") or f"{catalog}.{schema['name']}.{t['name']}"
                result.records.append(SourceRecord(
                    record_type="table", external_id=full_name, title=t["name"], status=t.get("table_type", ""),
                    owner=t.get("owner") or "",
                    url=f"{target.base_url}/explore/data/{'/'.join(quote(p, safe='') for p in (catalog, schema['name'], t['name']))}",
                    updated_at=str(t.get("updated_at") or ""),
                    data={
                        "catalog": catalog, "schema": schema["name"], "table_type": t.get("table_type", ""),
                        "format": t.get("data_source_format", ""), "comment": t.get("comment") or "",
                    },
                ))
    return result


# --- Jira Cloud ---

def _jira_test(target: Target) -> str:
    me = http.get_json(f"{target.base_url}/rest/api/3/myself", _basic(target))
    http.get_json(
        f"{target.base_url}/rest/api/3/search/jql", _basic(target),
        {"jql": target.settings["jql"], "maxResults": 1, "fields": "summary"},
    )
    return f"Connected as {me.get('displayName') or 'the token owner'}. The search filter is valid."


def _jira_fetch(target: Target) -> FetchResult:
    result = FetchResult()
    token = ""
    for _ in range(MAX_PAGES):
        page = http.get_json(
            f"{target.base_url}/rest/api/3/search/jql", _basic(target),
            {
                "jql": target.settings["jql"], "maxResults": 100,
                "fields": "summary,status,assignee,priority,duedate,labels,issuetype,updated",
                **({"nextPageToken": token} if token else {}),
            },
        )
        for issue in page.get("issues") or []:
            f = issue.get("fields") or {}
            status = f.get("status") or {}
            result.records.append(SourceRecord(
                record_type="issue", external_id=issue["key"], title=f.get("summary") or issue["key"],
                status=status.get("name", ""), owner=(f.get("assignee") or {}).get("displayName") or "",
                url=f"{target.base_url}/browse/{issue['key']}", updated_at=f.get("updated") or "",
                data={
                    "status_category": (status.get("statusCategory") or {}).get("key", ""),
                    "priority": (f.get("priority") or {}).get("name", ""), "due_date": f.get("duedate") or "",
                    "labels": f.get("labels") or [], "issue_type": (f.get("issuetype") or {}).get("name", ""),
                },
            ))
        token = page.get("nextPageToken") or ""
        if not token:
            return result
    raise _too_many_pages("issues")


# --- Confluence Cloud ---

def _confluence_cql(target: Target) -> str:
    spaces = ",".join(f'"{space}"' for space in target.items("spaces"))
    return f"type=page and space in ({spaces})"


def _confluence_test(target: Target) -> str:
    for space in target.items("spaces"):
        http.get_json(f"{target.base_url}/wiki/rest/api/space/{quote(space, safe='')}", _basic(target))
    return f"Connected. Can read spaces: {', '.join(target.items('spaces'))}."


def _confluence_fetch(target: Target) -> FetchResult:
    result = FetchResult()
    params: dict[str, Any] = {"cql": _confluence_cql(target), "expand": "version,space,history", "limit": 50}
    for _ in range(MAX_PAGES):
        page = http.get_json(f"{target.base_url}/wiki/rest/api/content/search", _basic(target), params)
        for item in page.get("results") or []:
            version = item.get("version") or {}
            web_path = (item.get("_links") or {}).get("webui", "")
            result.records.append(SourceRecord(
                record_type="page", external_id=str(item["id"]), title=item.get("title") or str(item["id"]),
                status=f"Version {version.get('number', '?')}", owner=(version.get("by") or {}).get("displayName") or "",
                url=f"{target.base_url}/wiki{web_path}" if web_path.startswith("/") else "",
                updated_at=version.get("when") or "",
                data={"space": (item.get("space") or {}).get("key", ""), "version": version.get("number")},
            ))
        # Only the query of the next link is used, so the token always goes to the saved address.
        next_link = (page.get("_links") or {}).get("next") or ""
        if not next_link:
            return result
        params = {**params, **dict(parse_qsl(urlsplit(next_link).query))}
    raise _too_many_pages("pages")


# --- SharePoint Online (Microsoft Graph) ---

_GRAPH = "https://graph.microsoft.com/v1.0"


def _graph_headers(target: Target) -> dict[str, str]:
    """Exchange the client secret for a token that lasts about an hour."""
    try:
        answer = http.post_form(
            f"https://login.microsoftonline.com/{quote(target.settings['tenant_id'], safe='')}/oauth2/v2.0/token",
            {
                "grant_type": "client_credentials", "client_id": target.settings["client_id"],
                "client_secret": target.token, "scope": "https://graph.microsoft.com/.default",
            },
        )
    except ConnectorError as err:
        if err.status not in (400, 401):
            raise
        raise ConnectorError(
            "Microsoft refused the sign-in. Check the tenant ID, application ID and client secret, "
            "and that the secret has not expired.", err.status,
        ) from None
    return {"Authorization": f"Bearer {answer['access_token']}"}


def _graph_pages(url: str, headers: dict[str, str], params: dict[str, Any], what: str) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    for _ in range(MAX_PAGES):
        page = http.get_json(url, headers, params)
        items += page.get("value") or []
        url, params = page.get("@odata.nextLink") or "", {}  # The link already holds the parameters.
        if not url:
            return items
        if not url.startswith(f"{_GRAPH}/"):
            raise ConnectorError("Microsoft Graph sent an unexpected next-page address")
    raise _too_many_pages(what)


def _sharepoint_libraries(target: Target, headers: dict[str, str]) -> list[dict[str, Any]]:
    """The chosen document libraries, or an error naming the ones that do exist."""
    address = urlsplit(target.base_url)
    site_path = f"{address.hostname}:{quote(address.path)}" if address.path else address.hostname
    site = http.get_json(f"{_GRAPH}/sites/{site_path}", headers)
    drives = _graph_pages(f"{_GRAPH}/sites/{site['id']}/drives", headers, {"$select": "id,name"}, "libraries")
    by_name = {d["name"].casefold(): d for d in drives}
    missing = [name for name in target.items("libraries") if name.casefold() not in by_name]
    if missing:
        found = ", ".join(sorted(d["name"] for d in drives)) or "none"
        raise ConnectorError(f"Library not found: {', '.join(missing)}. This site has: {found}.")
    return [by_name[name] for name in dict.fromkeys(n.casefold() for n in target.items("libraries"))]


def _sharepoint_test(target: Target) -> str:
    libraries = _sharepoint_libraries(target, _graph_headers(target))
    return f"Connected. Can read libraries: {', '.join(d['name'] for d in libraries)}."


def _sharepoint_fetch(target: Target) -> FetchResult:
    result = FetchResult()
    headers = _graph_headers(target)
    for drive in _sharepoint_libraries(target, headers):
        # Without a saved position, delta lists every item in all folders. Its last entry for an item is the current one.
        items = {item["id"]: item for item in _graph_pages(
            f"{_GRAPH}/drives/{quote(drive['id'], safe='')}/root/delta", headers, {"$top": 200}, "documents",
        )}
        for item in items.values():
            if "file" not in item or "deleted" in item:
                continue
            modified = item.get("lastModifiedDateTime") or ""
            result.records.append(SourceRecord(
                record_type="document", external_id=f"{drive['name']}/{item['id']}", title=item.get("name") or item["id"],
                status=f"Modified {modified[:10]}" if modified else "",
                owner=((item.get("lastModifiedBy") or {}).get("user") or {}).get("displayName") or "",
                url=item.get("webUrl") or "", updated_at=modified,
                data={"library": drive["name"], "size": item.get("size") or 0},
            ))
    return result


# --- GitHub Enterprise ---

def _github_headers(target: Target) -> dict[str, str]:
    return {**_bearer(target), "Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}


def _github_repo(target: Target, repo: str) -> dict[str, Any]:
    return http.get_json(f"{target.base_url}/repos/{repo}", _github_headers(target))


def _github_test(target: Target) -> str:
    for repo in target.items("repositories"):
        _github_repo(target, repo)
    return f"Connected. Can read {len(target.items('repositories'))} repositories."


def _github_fetch(target: Target) -> FetchResult:
    result = FetchResult()
    headers = _github_headers(target)
    for repo in target.items("repositories"):
        info = _github_repo(target, repo)
        branch_name = info.get("default_branch") or "main"
        branch = http.get_json(f"{target.base_url}/repos/{repo}/branches/{quote(branch_name, safe='')}", headers)
        protected = bool(branch.get("protected"))
        result.records.append(SourceRecord(
            record_type="repository", external_id=repo, title=repo,
            status="Protected" if protected else "Not protected", owner=(info.get("owner") or {}).get("login") or "",
            url=info.get("html_url") or "", updated_at=info.get("pushed_at") or "",
            data={
                "default_branch": branch_name, "protected": protected,
                "visibility": info.get("visibility", ""), "archived": bool(info.get("archived")),
            },
        ))
        try:
            alerts = http.get_json(
                f"{target.base_url}/repos/{repo}/dependabot/alerts", headers, {"state": "open", "per_page": 100}
            )
        except ConnectorError as err:
            if err.status not in (403, 404):
                raise
            result.notes.append(f"{repo}: security alerts are turned off or the token cannot read them")
            continue
        if len(alerts) == 100:
            result.notes.append(f"{repo}: only the first 100 open security alerts were read")
        for alert in alerts:
            advisory = alert.get("security_advisory") or {}
            result.records.append(SourceRecord(
                record_type="security_alert", external_id=f"{repo}#{alert['number']}",
                title=advisory.get("summary") or f"Security alert {alert['number']}",
                status=advisory.get("severity") or alert.get("state", ""), url=alert.get("html_url") or "",
                updated_at=alert.get("updated_at") or "",
                data={"repository": repo, "state": alert.get("state", ""), "advisory": advisory.get("ghsa_id", "")},
            ))
    return result


_EMAIL = SettingField("email", "Account email", "grc-service@company.com", "The Atlassian account that owns the token.", r"[^\s:@]+@[^\s:@]+")

CONNECTORS: dict[str, ConnectorDefinition] = {
    c.id: c
    for c in (
        ConnectorDefinition(
            "databricks", "Azure Databricks", "Data platform inventory from Unity Catalog",
            "Tables and owners are added to the asset inventory. Classification and retention stay with your data owners.",
            "https://adb-1234567890123456.7.azuredatabricks.net", r"https://[A-Za-z0-9.-]+\.azuredatabricks\.net", "PRAMAAN_DATABRICKS_TOKEN",
            "Access token for a service principal with USE CATALOG, USE SCHEMA and BROWSE on the catalogs below.",
            (SettingField("catalogs", "Catalogs", "prod, quality", "Separate names with commas.", r"[^/?#]{1,500}"),),
            _databricks_test, _databricks_fetch,
        ),
        ConnectorDefinition(
            "jira", "Jira", "Remediation tasks and deliverables",
            "Matching Jira issues are added to Issues & Remediation. When Jira marks one done, it still needs a retest here.",
            "https://company.atlassian.net", r"https://[A-Za-z0-9-]+\.atlassian\.net", "PRAMAAN_JIRA_TOKEN",
            "Atlassian API token for the account below. Jira Cloud only.",
            (_EMAIL, SettingField(
                "jql", "Issues to include (JQL)", "project = GRC AND labels = compliance",
                "Add a label such as CTL-A04-01 or A04 in Jira to link an issue to a control or area.",
            )),
            _jira_test, _jira_fetch,
        ),
        ConnectorDefinition(
            "confluence", "Confluence", "Policies, standards and procedures",
            "Pages and their versions are listed as synced records and can be kept as evidence for a control.",
            "https://company.atlassian.net", r"https://[A-Za-z0-9-]+\.atlassian\.net", "PRAMAAN_CONFLUENCE_TOKEN",
            "Atlassian API token for the account below. Confluence Cloud only.",
            (_EMAIL, SettingField("spaces", "Space keys", "GRC, POLICY", "Separate keys with commas.", r"~?[A-Za-z0-9]+(\s*,\s*~?[A-Za-z0-9]+)*")),
            _confluence_test, _confluence_fetch,
        ),
        ConnectorDefinition(
            "sharepoint", "SharePoint", "Policies, contracts and audit documents",
            "Documents and their last changes are listed as synced records and can be kept as evidence for a control.",
            "https://company.sharepoint.com/sites/GRC",
            r"https://[A-Za-z0-9-]+\.sharepoint\.com(/(sites|teams)/[A-Za-z0-9._-]+)?", "PRAMAAN_SHAREPOINT_SECRET",
            "Client secret of a Microsoft Entra app registration with the Microsoft Graph application permission "
            "Sites.Read.All, or Sites.Selected with read access granted to this site. SharePoint Online only.",
            (
                SettingField("tenant_id", "Tenant ID", "11111111-2222-3333-4444-555555555555", "Directory (tenant) ID of the app registration.", r"[A-Za-z0-9][A-Za-z0-9.-]{0,99}"),
                SettingField("client_id", "Application ID", "66666666-7777-8888-9999-000000000000", "Application (client) ID of the app registration.", r"[0-9A-Fa-f]{8}(-[0-9A-Fa-f]{4}){3}-[0-9A-Fa-f]{12}"),
                SettingField("libraries", "Document libraries", "Documents, Policies", "Separate names with commas.", r"[^/\\:*?\"<>|#]{1,500}"),
            ),
            _sharepoint_test, _sharepoint_fetch, token_label="Client secret",
        ),
        ConnectorDefinition(
            "github", "GitHub Enterprise", "Code change controls and security alerts",
            "Default-branch protection and open Dependabot alerts are listed as synced records and can be kept as evidence.",
            "https://api.github.com or https://github.company.com/api/v3",
            r"https://api\.github\.com|https://api\.[A-Za-z0-9-]+\.ghe\.com|https://[A-Za-z0-9.-]+(:\d+)?/api/v3", "PRAMAAN_GITHUB_TOKEN",
            "Read-only token with repository contents, metadata and Dependabot alerts access.",
            (SettingField(
                "repositories", "Repositories", "my-org/data-pipelines, my-org/iot-platform", "Separate with commas, as owner/name.",
                r"[\w.-]+/[\w.-]+(\s*,\s*[\w.-]+/[\w.-]+)*",
            ),),
            _github_test, _github_fetch,
        ),
    )
}


def is_valid_setting(setting: SettingField, value: str) -> bool:
    return re.fullmatch(setting.pattern, value) is not None
