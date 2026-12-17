"""Contract tests: Schemathesis generates requests from the OpenAPI schema
and validates every response against it (no 5xx, documented status codes,
response bodies matching the schema).

One check is excluded on purpose: positive_data_acceptance expects
schema-valid requests to be accepted, but this API also does semantic
validation the schema cannot express (email format, password length,
supported timezones) and correctly rejects those with 400.
"""

import pytest
import schemathesis
from hypothesis import settings
from schemathesis.checks import positive_data_acceptance


@pytest.fixture(scope="session")
def api_schema(base_url):
    return schemathesis.openapi.from_url(f"{base_url}/openapi.json")


schema = schemathesis.pytest.from_fixture("api_schema")


@schema.parametrize()
# derandomize keeps CI deterministic; drop it locally to explore new inputs.
@settings(max_examples=20, deadline=None, derandomize=True)
def test_api_contract(case):
    case.call_and_validate(excluded_checks=[positive_data_acceptance])
