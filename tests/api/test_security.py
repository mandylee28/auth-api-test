"""Security-focused tests: injection payloads, token tampering, malformed
requests, and hostile inputs must be rejected cleanly (4xx), never crash
the service (5xx) and never authenticate anyone."""

import pytest

SQL_INJECTION_PAYLOADS = [
    "' OR '1'='1",
    "' OR '1'='1' --",
    "alice@example.com'--",
    "'; DROP TABLE users;--",
    "' UNION SELECT email, password FROM users--",
]


@pytest.mark.parametrize("payload", SQL_INJECTION_PAYLOADS)
def test_sql_injection_in_login_email_does_not_authenticate(client, payload):
    resp = client.login(payload, "whatever123")
    assert resp.status_code == 401


@pytest.mark.parametrize("payload", SQL_INJECTION_PAYLOADS)
def test_sql_injection_in_login_password_does_not_authenticate(client, payload):
    resp = client.login("alice@example.com", payload)
    assert resp.status_code == 401


def test_users_table_survives_drop_table_attempt(client, valid_user):
    client.login("'; DROP TABLE users;--", "whatever123")
    # The seeded user can still log in: the payload was treated as a
    # literal string, not executed as SQL.
    resp = client.login(**valid_user)
    assert resp.status_code == 200


def test_sql_payload_password_is_stored_literally(client):
    payload = "x'; DROP TABLE users;--"
    resp = client.register("mallory@example.com", payload)
    assert resp.status_code == 201
    # The exact payload works as the password...
    assert client.login("mallory@example.com", payload).status_code == 200
    # ...but a truncated injection variant does not.
    assert client.login("mallory@example.com", "x'").status_code == 401


def test_tampered_token_is_rejected(client, valid_user):
    token = client.login(**valid_user).json()["access_token"]
    tampered = token[:-1] + ("0" if token[-1] != "0" else "1")
    assert client.me(tampered).status_code == 401


@pytest.mark.parametrize(
    "header",
    [
        "Bearer",  # scheme with no token
        "Bearer ",  # scheme with empty token
        "Token abc123",  # wrong scheme
        "abc123",  # no scheme at all
    ],
)
def test_malformed_authorization_header_is_rejected(client, header):
    resp = client.get_raw("/me", headers={"Authorization": header})
    assert resp.status_code == 401


def test_malformed_json_body_is_rejected(client):
    resp = client.post_raw(
        "/login",
        data="{not json",
        headers={"Content-Type": "application/json"},
    )
    assert resp.status_code == 422


def test_invalid_utf8_body_is_rejected(client):
    # Bytes that are not valid UTF-8 fail at the framework level (400),
    # before JSON parsing or schema validation (422) ever runs.
    resp = client.post_raw(
        "/login",
        data=b"\xff\xfe\xfd",
        headers={"Content-Type": "application/json"},
    )
    assert resp.status_code == 400


def test_wrong_content_type_is_rejected(client):
    resp = client.post_raw(
        "/login",
        data='{"email": "alice@example.com", "password": "Passw0rd!"}',
        headers={"Content-Type": "text/plain"},
    )
    assert resp.status_code == 422


def test_oversized_inputs_do_not_crash(client):
    long_email = "a" * 5000 + "@example.com"
    assert client.login(long_email, "whatever123").status_code == 401
    long_password = "P" * 10000
    resp = client.register("big@example.com", long_password)
    assert resp.status_code == 201
    assert client.login("big@example.com", long_password).status_code == 200


def test_script_payload_in_timezone_is_not_reflected(client):
    payload = "<script>alert(1)</script>"
    resp = client.get_time(payload)
    assert resp.status_code == 400
    assert payload not in resp.text


@pytest.mark.parametrize("at", [10**18, -1, 4102444801])
def test_out_of_range_timestamp_is_rejected_not_crash(client, at):
    resp = client.get_time("Asia/Singapore", at=at)
    assert resp.status_code == 422


def test_unknown_route_returns_404(client):
    assert client.get_raw("/admin").status_code == 404


def test_wrong_method_returns_405(client):
    assert client.get_raw("/login").status_code == 405
