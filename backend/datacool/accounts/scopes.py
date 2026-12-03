"""Which scope each API v1 route requires. A route absent from this table is
admin-only (fail closed); a test checks every route is listed."""

SCOPES = ("admin", "documents", "transmit", "restore", "registry:read", "registry:write", "policy:write",
          "audit:read")

P = "/api/v1/projects/{project_id}"
ROUTES: dict[tuple[str, str], str] = {
    ("GET", "/api/v1/policies/templates"): "registry:read",
    ("GET", "/api/v1/projects"): "registry:read",
    ("POST", "/api/v1/projects"): "admin",
    ("POST", "/api/v1/projects/default"): "admin",
    ("GET", P): "registry:read",
    ("DELETE", P): "admin",
    # Documents: import, batch processing, issues, file exports.
    ("POST", f"{P}/documents"): "documents",
    ("GET", f"{P}/documents"): "documents",
    ("DELETE", f"{P}/documents/{{document_id}}"): "documents",
    ("POST", f"{P}/process"): "documents",
    ("GET", f"{P}/summary"): "documents",
    ("GET", f"{P}/issues"): "documents",
    ("POST", f"{P}/issues/{{issue_id}}/resolve"): "documents",
    ("POST", f"{P}/exports"): "documents",
    ("GET", f"{P}/exports"): "documents",
    ("GET", f"{P}/exports/{{export_id}}/download"): "documents",
    ("GET", f"{P}/exports/{{export_id}}/file"): "documents",
    ("POST", "/api/v1/jobs"): "admin",
    ("GET", "/api/v1/jobs/{job_id}"): "documents",
    ("GET", "/api/v1/jobs/{job_id}/events"): "documents",
    ("POST", "/api/v1/jobs/{job_id}/cancel"): "documents",
    ("POST", "/api/v1/jobs/{job_id}/resume"): "documents",
    # Registry: original values in clear, only to accounts allowed to read them.
    ("GET", f"{P}/entities"): "registry:read",
    ("GET", f"{P}/dictionary"): "registry:read",
    ("POST", f"{P}/dictionary"): "registry:write",
    ("POST", f"{P}/entities/{{entity_id}}/merge"): "registry:write",
    ("POST", f"{P}/entities/{{entity_id}}/keep"): "registry:write",
    ("POST", f"{P}/suggestions/{{suggestion_id}}/reject"): "registry:write",
    ("POST", f"{P}/occurrences/{{occurrence_id}}/decision"): "registry:write",
    ("POST", f"{P}/occurrences/{{occurrence_id}}/split"): "registry:write",
    # Transmissions: pseudonymised text only, never original values.
    ("POST", f"{P}/transmissions"): "transmit",
    ("GET", f"{P}/transmissions/{{transmission_id}}"): "transmit",
    ("POST", f"{P}/transmissions/{{transmission_id}}/restore"): "restore",
    ("PUT", f"{P}/entities/external/{{source}}/{{external_id}}"): "registry:write",
    ("DELETE", f"{P}/entities/external/{{source}}/{{external_id}}"): "registry:write",
    ("GET", f"{P}/entities/external/{{source}}/{{external_id}}"): "registry:read",
    ("GET", f"{P}/policy"): "registry:read",
    ("PUT", f"{P}/policy"): "policy:write",
    ("GET", f"{P}/policy/versions"): "registry:read",
    ("POST", f"{P}/entities/{{entity_id}}/unmerge"): "registry:write",
    ("POST", f"{P}/suggestions/{{suggestion_id}}/reopen"): "registry:write",
    ("POST", f"{P}/issues/{{issue_id}}/reopen"): "documents",
    # Structured data: column samples show original values → registry:read.
    ("GET", f"{P}/documents/{{document_id}}/columns"): "registry:read",
    ("GET", f"{P}/documents/{{document_id}}/preview"): "registry:read",
    ("PUT", f"{P}/documents/{{document_id}}/columns/{{column_id}}"): "documents",
    ("GET", f"{P}/column-groups/suggestions"): "documents",
    ("POST", f"{P}/column-groups"): "documents",
    ("POST", f"{P}/restore"): "restore",
    ("POST", f"{P}/restore/file"): "restore",
    ("GET", "/api/v1/audit/verify"): "audit:read",
    # Detection model of the Mac application (ADR 0024): admin, refused in server mode.
    ("GET", "/api/v1/models/{name}"): "admin",
    ("POST", "/api/v1/models/{name}/download"): "admin",
    ("POST", "/api/v1/models/{name}/cancel"): "admin",
    ("POST", "/api/v1/models/{name}/import"): "admin",
    ("GET", "/api/v1/audit/events"): "audit:read",
    ("GET", f"{P}/audit/events"): "audit:read",
    ("GET", "/api/v1/service-accounts"): "admin",
    ("POST", "/api/v1/service-accounts"): "admin",
    ("DELETE", "/api/v1/service-accounts/{account_id}"): "admin",
}
PUBLIC = {("GET", "/api/v1/health")}


def required_scope(method: str, path: str) -> str:
    return ROUTES.get((method, path), "admin")
