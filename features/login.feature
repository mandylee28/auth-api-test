Feature: Login
  As a registered user
  I want to log in with my email and password
  So that I can access my account

  Scenario: Successful login returns a bearer token
    Given a registered user
    When the user logs in with the correct password
    Then the login succeeds and returns a bearer token

  Scenario Outline: Login is rejected for bad credentials
    Given a registered user
    When the user logs in with email "<email>" and password "<password>"
    Then the login is rejected without a token

    Examples:
      | email             | password       |
      | alice@example.com | wrong-password |
      | nobody@example.com | Passw0rd!      |
