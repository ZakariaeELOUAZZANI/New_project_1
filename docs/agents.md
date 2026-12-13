# AI agents

The first diagnostic agent produces an internal text draft from a ticket title and description. It has no tools, external write permissions or automatic delivery path. Ticket text is untrusted. Prompt instructions are not a security boundary.

Set ANTHROPIC_API_KEY and ANTHROPIC_MODEL in the local process environment to use ClaudeModel. Never commit credentials. Only synthetic tickets should be submitted during development; the provider receives ticket text. The adapter rejects incomplete and empty responses and uses a bounded request timeout.

The diagnostic function is not yet exposed through an API. LangGraph orchestration, tenant-scoped retrieval, structured outputs, persistent review and evaluation remain pending. Unit tests use a fake client and do not call Anthropic.
