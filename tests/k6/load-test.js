/**
 * k6 load test for the auth-api-test mock auth service.
 *
 * Repo path: tests/k6/load-test.js
 * What it exercises (one iteration = one realistic user flow):
 *   1. GET  /health  -> {"status": "ok"}
 *   2. POST /login   -> 200 + bearer token (alice@example.com / Passw0rd!)
 *   3. GET  /me      -> 200, using that iteration's own token
 *
 * Endpoints match app/main.py in the repo. No /reset call inside the test:
 * /reset clears ALL tokens, so calling it from one VU would break other
 * VUs' /me checks. Each iteration logs in fresh and uses its own token.
 *
 * Run locally (Mac):  brew install k6
 *   1. From the repo root, start the mock:
 *        uvicorn app.main:app --port 8000
 *   2. In another terminal:
 *        k6 run tests/k6/load-test.js
 *      (or: k6 run -e BASE_URL=http://127.0.0.1:8000 tests/k6/load-test.js)
 *
 * Load is deliberately light: 5 VUs, ~50 s total. This is a first load
 * test on a local mock, not a stress test of a deployed service.
 * Thresholds fail the run if >1% of requests fail or p95 > 500 ms.
 */

import http from 'k6/http';
import { check, sleep } from 'k6';

const BASE_URL = __ENV.BASE_URL || 'http://127.0.0.1:8000';

export const options = {
  stages: [
    { duration: '10s', target: 5 }, // ramp up to 5 virtual users
    { duration: '30s', target: 5 }, // hold
    { duration: '10s', target: 0 }, // ramp down
  ],
  thresholds: {
    http_req_failed: ['rate<0.01'], // fewer than 1% failed requests
    http_req_duration: ['p(95)<500'], // 95% of requests under 500 ms
  },
};

export default function () {
  // 1. Health check
  const health = http.get(`${BASE_URL}/health`);
  check(health, { 'health is 200': (r) => r.status === 200 });

  // 2. Login with the mock's known user
  const login = http.post(
    `${BASE_URL}/login`,
    JSON.stringify({ email: 'alice@example.com', password: 'Passw0rd!' }),
    { headers: { 'Content-Type': 'application/json' } },
  );
  check(login, {
    'login is 200': (r) => r.status === 200,
    'login returns a bearer token': (r) =>
      r.json('access_token') !== undefined && r.json('token_type') === 'bearer',
  });

  // 3. Authenticated request with this iteration's token
  const token = login.json('access_token');
  const me = http.get(`${BASE_URL}/me`, {
    headers: { Authorization: `Bearer ${token}` },
  });
  check(me, {
    'me is 200': (r) => r.status === 200,
    'me returns the logged-in user': (r) => r.json('email') === 'alice@example.com',
  });

  sleep(1);
}
