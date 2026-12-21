# Jira Cloud integration

The internal JiraReader retrieves issue summary, status and priority using Jira REST API v3. It performs GET only, restricts the host to Jira Cloud, disables redirects, bounds response size and validates issue keys against a server-supplied project allowlist.

The caller must supply a dedicated read-only authenticated HTTPX client and a project allowlist derived from the authenticated tenant. Never accept credentials, host or allowlists from a browser request. Use synthetic Jira issues only. No credentials are stored by this adapter.

This is the first integration increment: tenant configuration, authenticated import endpoint, duplicate prevention, dashboard and live verification are pending. The adapter does not create, update or comment on Jira issues.

Run `pytest test_jira_client.py` from backend.
