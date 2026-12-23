"""BDD scenarios for login, written in Gherkin (features/login.feature).

The feature file describes the behaviour the way a product owner would;
these step definitions are the glue that runs it against the API. They
reuse the same ``client`` and ``valid_user`` fixtures as the plain
pytest tests, so the BDD layer adds readability, not a second setup.
"""

from pytest_bdd import given, parsers, scenarios, then, when

scenarios("../features/login.feature")


@given("a registered user", target_fixture="registered_user")
def registered_user(valid_user):
    return valid_user


@when("the user logs in with the correct password", target_fixture="response")
def login_with_correct_password(client, registered_user):
    return client.login(**registered_user)


@when(
    parsers.parse('the user logs in with email "{email}" and password "{password}"'),
    target_fixture="response",
)
def login_with_credentials(client, email, password):
    return client.login(email, password)


@then("the login succeeds and returns a bearer token")
def login_succeeds(response):
    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert len(body["access_token"]) >= 32


@then("the login is rejected without a token")
def login_is_rejected(response):
    assert response.status_code == 401
    assert "access_token" not in response.json()
