# NUMIDIA AI Knowledge Graph

Local SQLite relation store, separated logically by workspace. Each relation records subject, predicate, object, source reference, evidence excerpt, review status and creation time. New relations are proposed, never automatically accepted. Authenticated API supports search, proposal, review and deletion. Accepted means an operator accepted the entry, not that independent verification has occurred. Source references and evidence are supplied by the operator and are not automatically verified.

No automatic extraction, graph visualization, semantic graph traversal or chat integration is implemented yet. Data is plaintext on disk; use OS access controls and encryption. Workspaces are not independent user security boundaries.
