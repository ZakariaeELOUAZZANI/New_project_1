# Jira Cloud integration

The internal JiraReader retrieves issue summary, status and priority using Jira REST API v3. It performs GET only, restricts the host to Jira Cloud, disables redirects, bounds response size and validates issue keys against a server-supplied project allowlist.

The caller must supply a dedicated read-only authenticated HTTPX client and a project allowlist derived from the authenticated tenant. Never accept credentials, host or allowlists from a browser request. Use synthetic Jira issues only. No credentials are stored by this adapter.

Tenant configuration, authenticated import, duplicate prevention and dashboard are implemented. Live verification is pending. The adapter does not create, update or comment on Jira issues.

Run `pytest test_jira_client.py` from backend.

## Authenticated issue preview

Set JIRA_TENANT_CONFIG in the server environment to a JSON object keyed by tenant ID. Each entry contains url, email, token and projects (an array of allowed project keys). Use a dedicated read-only credential and never commit the configuration. Docker Compose passes this variable to the API. Authenticated users can GET /jira/issues/{key} to preview summary, status and priority from their own configured Jira instance. No browser-supplied host or credentials are accepted. Missing configuration returns 503; disallowed projects return 404. Import persistence, duplicate prevention and UI are implemented; live tests remain pending.


## Persistent Jira import

Run `alembic upgrade head` to apply migration 0007. Authenticated users can POST /jira/issues/{key}/import to create a local ticket from an authorized Jira issue. The response contains ticket_id and created. Repeated imports of the same tenant, site and issue key return the existing ticket without overwriting local changes. Imported tickets start open; Jira priority is mapped to local priority and the original status is recorded in the description. Jira remains read-only. Dashboard integration is implemented; live verification is pending.

## Dashboard import

Sign in, enter a synthetic issue key such as SUP-123, preview its summary, status and priority, then select Import ticket. The dashboard refreshes local tickets, clears filters and opens the imported ticket's draft review. Repeated imports reuse the existing ticket. No Jira credentials are entered in the browser and no Jira issue is modified. Run `npm test` and `npm run build` in frontend. Live Jira and browser verification remain pending.
