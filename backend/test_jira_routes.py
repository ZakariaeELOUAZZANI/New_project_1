import json

import pytest
from fastapi import HTTPException

from jira_routes import tenant_config


def test_tenant_configuration_isolated(monkeypatch):
    config = {"url": "https://demo.atlassian.net", "email": "demo@example.test",
              "token": "synthetic-token", "projects": ["DEMO"]}
    monkeypatch.setenv("JIRA_TENANT_CONFIG", json.dumps({"tenant-a": config}))
    assert tenant_config("tenant-a") == config
    with pytest.raises(HTTPException) as error:
        tenant_config("tenant-b")
    assert error.value.status_code == 503


@pytest.mark.parametrize("value", ["not-json", "[]", '{"tenant-a": {}}'])
def test_invalid_configuration(monkeypatch, value):
    monkeypatch.setenv("JIRA_TENANT_CONFIG", value)
    with pytest.raises(HTTPException) as error:
        tenant_config("tenant-a")
    assert error.value.status_code == 503
