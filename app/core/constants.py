"""Shared constants."""

ABSTENTION_MESSAGE = "I don't know based on the available authorized sources."

# External responses must not distinguish missing vs unauthorized resources.
RESOURCE_UNAVAILABLE_MESSAGE = ABSTENTION_MESSAGE

API_KEY_HEADER = "X-API-Key"

MAX_GRAPH_NODE_EXECUTIONS = 8
MAX_RETRIEVAL_ATTEMPTS = 2
MAX_QUERY_REWRITES = 1

# Reciprocal-rank fusion constant (rank 1 ≈ 1/(RRF_K+1)).
RRF_K = 10

# Minimum fused score to attempt an answer (keep below single-source rank-1 RRF).
MIN_EVIDENCE_SCORE = 0.005

# HTTP / provider timeouts (seconds)
HTTP_CONNECT_TIMEOUT = 5.0
HTTP_TOTAL_TIMEOUT = 30.0
LLM_TIMEOUT = 60.0
DB_STATEMENT_TIMEOUT_MS = 15_000