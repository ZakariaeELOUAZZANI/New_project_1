# Retrieval

The local baseline hashes case-folded word tokens into 384 signed dimensions and normalizes the result. It is deterministic and suitable for synthetic demonstrations, but hash collisions and missing semantic relationships limit accuracy. Punctuation-only chunks remain unindexed. Search filters by authenticated tenant before ranking. PostgreSQL performs exact cosine ranking; SQLite is a small-data fallback. No approximate index is configured. The reindex endpoint is administrator-only and processes missing embeddings for the caller's tenant. Before production, add bounded batch processing, semantic embeddings, retrieval evaluation and database integration tests. No document text is sent to an external provider.


## Semantic adapter (staged)

A local CPU adapter for sentence-transformers/all-MiniLM-L6-v2 is available in embeddings.py. Install the optional dependency with `pip install 'sentence-transformers>=3,<6'` and provision the model in the local Hugging Face cache before use. The adapter loads cached weights only and does not transmit document text. Unit tests inject a fake encoder; they do not measure semantic quality. The existing retrieval path intentionally remains lexical until model identity is persisted and existing vectors can be rebuilt safely. Never compare vectors from different embedding models.

## Model identity

Migration 0008 labels existing non-null vectors as hashed-token-v1. Ingestion and reindexing record the lexical model; retrieval excludes vectors with other or missing model identities. Semantic activation remains pending. Apply migrations before starting the API.

## Opt-in semantic retrieval

For local development, install the optional encoder dependency and cache the model as described in the retrieval notes. Set EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2 in the API process, restart, and call POST /knowledge/reindex as an administrator for each tenant. Schedule downtime during this switch: old vectors are excluded until rebuilt. The default remains hashed-token-v1. To roll back, unset the variable, restart and reindex each tenant again. The rebuild is synchronous and intended for small demo datasets; large deployments need bounded jobs. No automatic fallback mixes vector models. Real model quality and PostgreSQL integration remain to be verified.
