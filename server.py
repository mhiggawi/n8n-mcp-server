#!/usr/bin/env python3
"""MCP Server for n8n — manage workflows, executions, and more."""

import httpx
import json
import os
from mcp.server.fastmcp import FastMCP

N8N_BASE_URL = os.environ.get("N8N_BASE_URL", "https://n8n.clouditech-me.com")
N8N_API_KEY  = os.environ.get("N8N_API_KEY", "")

mcp = FastMCP("n8n")

def headers():
    return {
        "X-N8N-API-KEY": N8N_API_KEY,
        "Content-Type": "application/json",
        "Accept": "application/json",
    }

def api(method: str, path: str, **kwargs):
    url = f"{N8N_BASE_URL}/api/v1{path}"
    with httpx.Client(timeout=30) as client:
        resp = client.request(method, url, headers=headers(), **kwargs)
        try:
            return resp.json()
        except Exception:
            return {"status_code": resp.status_code, "text": resp.text}


# ─── WORKFLOWS ───────────────────────────────────────────────────────────────

@mcp.tool()
def list_workflows(active_only: bool = False) -> str:
    """List all workflows in n8n."""
    result = api("GET", "/workflows?limit=100")
    workflows = result.get("data", [])
    if active_only:
        workflows = [w for w in workflows if w.get("active")]
    out = []
    for w in workflows:
        out.append({
            "id":     w.get("id"),
            "name":   w.get("name"),
            "active": w.get("active"),
            "tags":   [t.get("name") for t in w.get("tags", [])],
        })
    return json.dumps(out, ensure_ascii=False, indent=2)


@mcp.tool()
def get_workflow(workflow_id: str) -> str:
    """Get full details of a workflow including all nodes and connections."""
    result = api("GET", f"/workflows/{workflow_id}")
    return json.dumps(result, ensure_ascii=False, indent=2)


@mcp.tool()
def create_workflow(workflow_json: str) -> str:
    """Create a new workflow. Pass the full workflow JSON as a string."""
    try:
        data = json.loads(workflow_json)
    except json.JSONDecodeError as e:
        return json.dumps({"error": f"Invalid JSON: {e}"})
    result = api("POST", "/workflows", json=data)
    return json.dumps(result, ensure_ascii=False, indent=2)


@mcp.tool()
def update_workflow(workflow_id: str, workflow_json: str) -> str:
    """Update an existing workflow. Pass the full updated workflow JSON."""
    try:
        data = json.loads(workflow_json)
    except json.JSONDecodeError as e:
        return json.dumps({"error": f"Invalid JSON: {e}"})
    result = api("PUT", f"/workflows/{workflow_id}", json=data)
    return json.dumps(result, ensure_ascii=False, indent=2)


@mcp.tool()
def activate_workflow(workflow_id: str) -> str:
    """Activate a workflow (turn it ON)."""
    result = api("POST", f"/workflows/{workflow_id}/activate")
    return json.dumps(result, ensure_ascii=False, indent=2)


@mcp.tool()
def deactivate_workflow(workflow_id: str) -> str:
    """Deactivate a workflow (turn it OFF)."""
    result = api("POST", f"/workflows/{workflow_id}/deactivate")
    return json.dumps(result, ensure_ascii=False, indent=2)


@mcp.tool()
def delete_workflow(workflow_id: str) -> str:
    """Delete a workflow permanently."""
    result = api("DELETE", f"/workflows/{workflow_id}")
    return json.dumps(result, ensure_ascii=False, indent=2)


# ─── EXECUTIONS ──────────────────────────────────────────────────────────────

@mcp.tool()
def list_executions(workflow_id: str = "", limit: int = 20, status: str = "") -> str:
    """
    List recent executions.
    - workflow_id: filter by workflow (optional)
    - status: 'success', 'error', 'waiting' (optional)
    - limit: max results (default 20)
    """
    params = f"?limit={limit}"
    if workflow_id:
        params += f"&workflowId={workflow_id}"
    if status:
        params += f"&status={status}"
    result = api("GET", f"/executions{params}")
    executions = result.get("data", [])
    out = []
    for e in executions:
        out.append({
            "id":          e.get("id"),
            "workflow_id": e.get("workflowId"),
            "status":      e.get("status"),
            "started":     e.get("startedAt"),
            "finished":    e.get("stoppedAt"),
        })
    return json.dumps(out, ensure_ascii=False, indent=2)


@mcp.tool()
def get_execution(execution_id: str) -> str:
    """Get full details of a specific execution including all node outputs."""
    result = api("GET", f"/executions/{execution_id}")
    return json.dumps(result, ensure_ascii=False, indent=2)


@mcp.tool()
def delete_execution(execution_id: str) -> str:
    """Delete an execution record."""
    result = api("DELETE", f"/executions/{execution_id}")
    return json.dumps(result, ensure_ascii=False, indent=2)


# ─── CREDENTIALS ─────────────────────────────────────────────────────────────

@mcp.tool()
def list_credentials() -> str:
    """List all saved credentials in n8n (names and types only, no secrets)."""
    result = api("GET", "/credentials")
    creds = result.get("data", [])
    out = [{"id": c.get("id"), "name": c.get("name"), "type": c.get("type")} for c in creds]
    return json.dumps(out, ensure_ascii=False, indent=2)


# ─── TAGS ────────────────────────────────────────────────────────────────────

@mcp.tool()
def list_tags() -> str:
    """List all workflow tags."""
    result = api("GET", "/tags")
    return json.dumps(result.get("data", []), ensure_ascii=False, indent=2)


# ─── VARIABLES ───────────────────────────────────────────────────────────────

@mcp.tool()
def list_variables() -> str:
    """List all n8n environment variables."""
    result = api("GET", "/variables")
    return json.dumps(result, ensure_ascii=False, indent=2)


# ─── HEALTH ──────────────────────────────────────────────────────────────────

@mcp.tool()
def n8n_health() -> str:
    """Check if n8n is running and reachable."""
    try:
        with httpx.Client(timeout=10) as client:
            resp = client.get(f"{N8N_BASE_URL}/healthz")
            return json.dumps({"status": "ok", "code": resp.status_code})
    except Exception as e:
        return json.dumps({"status": "error", "error": str(e)})


if __name__ == "__main__":
    mcp.run(transport="stdio")
