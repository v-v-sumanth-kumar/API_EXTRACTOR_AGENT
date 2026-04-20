import json
import os
import re
from openai import OpenAI
from agent.react_loop import run_agent_loop, BASE_URL
from agent.prompts import (
    DISCOVERY_SYSTEM_PROMPT,
    ROUTE_EXTRACTION_SYSTEM_PROMPT,
    SCHEMA_EXTRACTION_SYSTEM_PROMPT,
)


def run_orchestrator(repo_path: str, github_url: str) -> list:
    api_key = os.getenv("XAI_API_KEY")
    if not api_key:
        raise RuntimeError("XAI_API_KEY not set. Get a key from console.x.ai")

    client = OpenAI(api_key=api_key, base_url=BASE_URL)

    print(f"\n🚀 Starting API extraction for: {github_url}")
    print(f"📂 Repo path: {repo_path}\n")

    # ── Sub-Agent 1: Discovery ──
    discovery_result = run_agent_loop(
        client=client,
        system_prompt=DISCOVERY_SYSTEM_PROMPT,
        user_message=f"Explore this repository and map its structure. Repo: {github_url}",
        repo_path=repo_path,
        agent_name="🔍 Discovery Agent",
        max_turns=25,
    )
    discovery = _safe_parse(discovery_result)
    print(f"\n📋 Discovery summary:")
    print(f"   Stack: {discovery.get('stack', 'unknown')}")
    print(f"   Route files: {len(discovery.get('route_files', []))}")
    print(f"   Model files: {len(discovery.get('model_files', []))}")
    print(f"   Auto-CRUD: {discovery.get('auto_crud_framework', 'none')}")

    # ── Sub-Agent 2: Route Extraction ──
    route_context = json.dumps(discovery, indent=2)
    route_result = run_agent_loop(
        client=client,
        system_prompt=ROUTE_EXTRACTION_SYSTEM_PROMPT,
        user_message=(
            f"Extract all API endpoints from this {discovery.get('stack', '')} repository.\n\n"
            f"Discovery context:\n{route_context}\n\n"
            f"Read the route files listed above and extract every HTTP endpoint. "
            f"Also check the entry points for any routes registered directly there."
        ),
        repo_path=repo_path,
        agent_name="🛣️  Route Agent",
        max_turns=40,
    )
    routes = _safe_parse(route_result)
    raw_endpoints = routes.get("endpoints", [])
    print(f"\n🛣️  Route extraction: {len(raw_endpoints)} endpoints found")

    # ── Sub-Agent 3: Schema Extraction ──
    batches = _batch_endpoints(raw_endpoints, batch_size=20)
    enriched = []

    for i, batch in enumerate(batches):
        batch_msg = (
            f"Enrich these endpoints with request/response schemas.\n\n"
            f"Model files available: {json.dumps(discovery.get('model_files', []))}\n\n"
            f"Endpoints to enrich (batch {i+1}/{len(batches)}):\n{json.dumps(batch, indent=2)}"
        )
        schema_result = run_agent_loop(
            client=client,
            system_prompt=SCHEMA_EXTRACTION_SYSTEM_PROMPT,
            user_message=batch_msg,
            repo_path=repo_path,
            agent_name=f"📐 Schema Agent (batch {i+1}/{len(batches)})",
            max_turns=40,
        )
        schema_data = _safe_parse(schema_result)
        enriched.extend(schema_data.get("endpoints", batch))

    print(f"\n📐 Schema enrichment: {len(enriched)} endpoints with schemas")

    final = _deduplicate(enriched)
    print(f"✨ Final: {len(final)} unique endpoints")
    return final


def _safe_parse(raw: str) -> dict:
    if not raw:
        return {}
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        m = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', raw, re.DOTALL)
        if m:
            try:
                return json.loads(m.group(1))
            except json.JSONDecodeError:
                pass
        start = raw.find('{')
        if start >= 0:
            try:
                return json.loads(raw[start:])
            except json.JSONDecodeError:
                pass
        print(f"   ⚠️  Could not parse agent output: {raw[:200]}...")
        return {}


def _batch_endpoints(endpoints: list, batch_size: int = 20) -> list[list]:
    if not endpoints:
        return []
    return [endpoints[i:i + batch_size] for i in range(0, len(endpoints), batch_size)]


def _deduplicate(endpoints: list) -> list:
    seen = set()
    result = []
    for ep in endpoints:
        key = f"{ep.get('method', 'GET').upper()}:{ep.get('path', '').lower().rstrip('/')}"
        if key not in seen:
            seen.add(key)
            result.append({
                "method": ep.get("method", "GET").upper(),
                "path": ep.get("path", ""),
                "description": ep.get("description", ""),
                "request_schema": ep.get("request_schema", {}),
                "response_schema": ep.get("response_schema", {}),
            })
    return result
