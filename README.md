# auth-api-tests

[![Tests](https://github.com/mandylee28/auth-api-test/actions/workflows/test.yml/badge.svg)](https://github.com/mandylee28/auth-api-test/actions/workflows/test.yml)

API test framework (Python, pytest, requests) for a mock authentication service.

Built to practise test design for identity flows: login, token handling, error behaviour.

Covers registration, login, logout, two-factor auth, account lockout, token refresh, cross-timezone time, and multilingual messages — 152 tests, 100% coverage of `app/` enforced in CI.

The same service is also exercised with Playwright, Cypress, k6 load tests, security tests, Schemathesis contract tests, Selenium smoke tests, and a Docker container (see below), with CI on both GitHub Actions and GitLab CI.

## Run locally

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
pytest
```

The test session starts the mock service on a free port automatically.

To test an already running server instead: `AUTH_BASE_URL=http://host:port pytest`

## Run with Docker

The mock service is packaged as a Docker image (runtime dependencies only, non-root user, health check included):

```bash
docker build -t auth-api-test .
docker run --rm -p 8000:8000 auth-api-test
```

Then open http://127.0.0.1:8000/docs for the API documentation, or run the full API test suite against the container:

```bash
AUTH_BASE_URL=http://127.0.0.1:8000 pytest --ignore=tests/test_playwright_smoke.py
```

## Beyond pytest

- **Playwright** (`tests/test_playwright_smoke.py`, 4 tests): checks the `/docs` page, the OpenAPI spec, `/health`, and `/login` through the browser/API request context.
- **Cypress** (`cypress/e2e/smoke.cy.js`, 3 tests): smoke-checks `/docs`, `/health`, and the login → `/me` flow.
- **k6** (`tests/k6/load-test.js`): load test with 5 virtual users (10s ramp up, 30s hold, 10s ramp down), each iteration running health → login → `/me` with its own token. Thresholds: failed requests under 1%, p95 response time under 500ms.
- **Security** (`tests/api/test_security.py`, 27 tests): SQL injection payloads in login/register, token tampering, malformed Authorization headers and JSON bodies, oversized inputs, script payloads, out-of-range timestamps — hostile input must be rejected with 4xx, never crash the service or authenticate anyone.
- **Schemathesis** (`tests/test_contract.py`): property-based contract tests generated from the OpenAPI schema — every response must match the documented status codes and schemas, with no 5xx. Adding it surfaced undocumented error responses (now declared in the API) and an out-of-range timestamp crash (now bounded).
- **Selenium** (`tests/test_selenium_smoke.py`, 3 tests): the same smoke checks as Cypress through a real headless Chrome via WebDriver. Runs where Chrome is installed (GitHub Actions, local Mac) and skips cleanly where it is not (GitLab pytest job).
- **BDD** (`features/login.feature`, 3 scenarios): login behaviour written in Gherkin (Given/When/Then) and run with pytest-bdd — the feature file reads the way a product owner would describe it, and the step definitions (`tests/test_login_bdd.py`) reuse the same client fixture as the plain pytest tests.

## CI

- **GitHub Actions** (`.github/workflows/test.yml`) runs on push and pull requests to `main`, plus manual dispatch:
  - `test` job: ruff lint/format check, the 152 pytest tests, HTML report artifact, and a 100% coverage gate with an HTML coverage artifact.
  - `docker` job: builds the image, runs the service in a container (with the same short token TTLs the tests use), and runs the full 152-test suite against the container.
- **GitLab CI** (`.gitlab-ci.yml`) runs four jobs: `pytest`, `playwright`, `k6`, and `cypress`.

## Test reports

```
pytest --html=report.html --self-contained-html # HTML report
pytest --junitxml=report.xml # JUnit XML for the summary tool
python tools/summarize_failures.py report.xml # failure summary
coverage combine # merge server coverage data
coverage report -m # coverage report (CI enforces 100%)
```

CI uploads the HTML report and the coverage report as artifacts (`test-report` and `coverage-report`) on every run.

## Design

- `app/` mock service (FastAPI), the system under test
- `app/db.py` SQLite storage for users (stdlib `sqlite3`); tests use a separate database file
- `locales/` one JSON file per language; messages are picked by `Accept-Language`, English fallback; translations are managed in Crowdin and synced back as pull requests (see `crowdin.yml`)
- `lib/client.py` API client; tests never call `requests` directly
- `tests/conftest.py` session-scoped server fixture, per-test state reset for isolation
- `tests/api/` test cases, using `parametrize` for data-driven checks
- `Dockerfile` packages only the service (fastapi + uvicorn), so the image stays small; test tooling stays outside it

## Covered so far

152 tests, 100% coverage of `app/` (CI enforces `--fail-under=100`).

Week 1: login success, bad credentials (without leaking which emails exist), empty and missing fields, token validation on a protected endpoint.

Week 2: account lockout (5 failed logins, 5-minute lock, 423), 2FA (temp token + code, bob only), token expiry (1 hour) and refresh token rotation (7 days), logout revokes the access token and its paired refresh token.

Week 3: GitHub Actions CI runs pytest on push and PR to main, HTML test report (pytest-html, uploaded as a CI artifact), failure summary tool (`tools/summarize_failures.py` reads a JUnit XML report).

Week 4: ruff lint and format check in CI, and 100% coverage enforced in CI. Multilingual messages (English, Simplified Chinese, Traditional Chinese, Malay) for auth errors and the time message; adding a language is one new JSON file, covered by tests automatically. Cross-timezone time (`GET /time` for Bangkok, Singapore, Seoul, Tokyo, London and New York; the same instant shown in each local time, 400 for an unsupported timezone). SQLite storage for users with `POST /register` (email format and password length checks, duplicate email returns 409, success returns 201; registered users survive a server restart).

Translations: managed in Crowdin (free plan) — the GitHub integration syncs `locales/en.json` as the source and returns translations as pull requests, which CI validates. `crowdin.yml` sets a custom commit message without `[ci skip]`, so Crowdin pull requests trigger CI.

Later additions: GitLab CI with Playwright smoke tests, a k6 load test, and Cypress smoke tests; then a Dockerfile plus a GitHub Actions `docker` job that runs the full suite against the containerised service; then security tests, Schemathesis contract tests, and Selenium smoke tests.

## Roadmap

Week 2: account lockout, 2FA, token expiry and refresh, logout. (done)

Week 3: GitHub Actions CI, HTML report, failure summary tool. (done)

Week 4: lint and coverage gates, multilingual messages, cross-timezone time, SQLite storage, user registration. (done)

Week 5: more `/time` timezones (Tokyo, London, New York), Crowdin translation management. (done)

Week 6: GitLab CI, Playwright, k6 load testing, Cypress. (done)

Week 7: Docker image and containerised test run in CI. (done)

Week 8: security tests, Schemathesis contract testing, Selenium smoke tests. (done)
