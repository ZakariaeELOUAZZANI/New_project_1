# AI agents

The first diagnostic agent produces an internal text draft from a ticket title and description. It has no tools, external write permissions or automatic delivery path. Ticket text is untrusted. Prompt instructions are not a security boundary.

Set ANTHROPIC_API_KEY and ANTHROPIC_MODEL in the local process environment to use ClaudeModel. Never commit credentials. Only synthetic tickets should be submitted during development; the provider receives ticket text. The adapter rejects incomplete and empty responses and uses a bounded request timeout.

The diagnostic runs within LangGraph via the draft generation endpoint. Evaluation and live model tests remain pending. Unit tests use a fake client and do not call Anthropic.

## Documentation agent

`document_answer` accepts up to five retrieved passages and returns an internal JSON-derived draft with validated source IDs, document IDs, titles and chunk positions. Duplicate citations are removed; unknown IDs and malformed responses are rejected. Empty retrieval returns a fixed response without calling Claude. The caller must supply tenant-scoped passages from the retrieval layer; the agent itself does not query the database or enforce tenant ownership. Citation validation checks references, not factual entailment. The workflow now retrieves evidence and saves drafts for human review; semantic embeddings and live provider tests remain pending.


## Retrieval integration

`answer_from_knowledge` retrieves up to five passages using the authenticated identity’s tenant ID and passes them to the documentation agent. The search endpoint shares the same retrieval function. This internal service is not yet exposed as an agent API; callers must supply a server-authenticated identity. Semantic embeddings and end-to-end isolation tests remain pending.


## Code analysis agent

`analyze_code` produces an internal analysis draft from a question and up to five caller-supplied code excerpts (8000 characters each). It validates citation IDs and returns source paths without echoing the raw excerpts. Empty evidence does not invoke the model. The function has no repository access, execution tools or delivery mechanism. Callers must authorize repository access, enforce tenant ownership and remove secrets before passing excerpts to the model. Citation validity does not establish factual correctness. Read-only retrieval and orchestration are implemented internally; the draft endpoint accepts optional authorized code paths.

## Read-only GitHub source retrieval

`GitHubReader` uses GET requests to the GitHub contents API with a server-supplied tenant repository allowlist. It rejects unsupported or sensitive paths, oversized responses and common secret patterns. Use only synthetic source files and a dedicated read-only credential configured outside the repository. Secret detection is heuristic, not a guarantee; review source before sending it to a model. The internal `analyze_from_github` service connects the reader to the code agent using a server-authenticated identity. The draft endpoint exposes optional authorized code retrieval. Tests use HTTPX mock transport; no live GitHub request is required.

The service accepts at most five paths, deduplicates them and aborts before model invocation if any read fails. Repository permissions must be supplied by trusted server configuration; persistent allowlists and live integration tests remain pending.


## Response drafting agent

`draft_response` consumes internal diagnostic, documentation and code reports. Only cited findings enter its evidence list, with distinct reference numbers across report types. It validates JSON and citation identifiers, deduplicates references and always returns pending_review. It does not send messages or perform external actions. Prompt instructions discourage disclosure of internal code and secrets but do not guarantee safe output; a human must inspect the draft. Callers must provide authorized, tenant-scoped reports. LangGraph orchestration and persistent approval are implemented. See [review workflow](review.md).

## LangGraph orchestration

`run_support` in `backend/orchestrator.py` executes diagnostic, tenant-scoped documentation retrieval, optional authorized GitHub analysis, and response drafting sequentially. The graph returns an internal pending_review draft only. It stops on errors and does not send messages or mutate external systems. Callers must provide a server-authenticated identity and a trusted repository reader. The draft API invokes this workflow with optional authorized GitHub code retrieval; persistent approvals are implemented. Live integration validation remains pending. Run `pytest test_orchestrator.py` from backend after installing requirements.

## Optional GitHub evidence in draft generation

Set GITHUB_TENANT_CONFIG in the server environment to a JSON object keyed by tenant ID, with each entry containing repositories (an array of owner/repo strings) and token (a dedicated read-only credential). Never commit real configuration. Docker Compose passes the variable to the API. POST /tickets/{ticket_id}/drafts optionally accepts {"repository":"demo/repo","paths":["api.py"]}; existing bodyless requests still work. Only the authenticated tenant's allowlist is used. Missing configuration returns 503, disallowed repositories return 404, and retrieval failures abort generation. Drafts remain pending human review and no external writes occur. Use synthetic code only; secret screening is heuristic. The draft review panel accepts an optional owner/repository and one to five file paths (one per line). Leave both fields empty to generate without GitHub evidence. The server still enforces tenant authorization; no credentials are entered in the browser. Live integration and browser verification remain pending.
