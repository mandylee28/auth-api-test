"""Playwright smoke tests for the mock auth service.

Browser test: the FastAPI Swagger UI docs page loads.
API tests: Playwright's APIRequestContext drives the same /health and /login
endpoints the pytest/requests suite covers — Playwright as an API client.

Runs under the existing session-scoped ``base_url`` fixture in conftest.py,
which starts the mock service on a free port.
"""

import re

from playwright.sync_api import expect


def test_docs_page_loads(page, base_url):
    # The docs page is a JS app (Swagger UI served from CDN), so assert on
    # what is deterministic without JS rendering: the page title and the
    # swagger-ui mount point in the DOM.
    page.goto(f"{base_url}/docs")
    expect(page).to_have_title(re.compile("Mock Auth Service"))
    expect(page.locator("#swagger-ui")).to_have_count(1)


def test_openapi_spec_via_playwright_api(playwright, base_url):
    # The data behind the docs page: the OpenAPI spec itself.
    ctx = playwright.request.new_context(base_url=base_url)
    try:
        resp = ctx.get("/openapi.json")
        assert resp.status == 200
        assert resp.json()["info"]["title"] == "Mock Auth Service"
    finally:
        ctx.dispose()


def test_health_via_playwright_api(playwright, base_url):
    ctx = playwright.request.new_context(base_url=base_url)
    try:
        resp = ctx.get("/health")
        assert resp.status == 200
        assert resp.json() == {"status": "ok"}
    finally:
        ctx.dispose()


def test_login_via_playwright_api(playwright, base_url):
    ctx = playwright.request.new_context(base_url=base_url)
    try:
        ctx.post("/reset")
        resp = ctx.post(
            "/login",
            data={"email": "alice@example.com", "password": "Passw0rd!"},
        )
        assert resp.status == 200
        body = resp.json()
        assert body["access_token"]
        assert body["token_type"] == "bearer"
    finally:
        ctx.dispose()
