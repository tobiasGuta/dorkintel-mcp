# Security and reliability

DorkIntel is an experimental local tool for authorized public-resource index research. The operator is responsible for interpreting program scope and provider terms. Do not use it to search for credentials or personal data.

## Trust model

The operator controls scope, expiry, provider credentials and database path outside MCP. The AI may request supported public-resource templates for exact allowed hosts, but cannot supply arbitrary provider URLs or raw operators. The server checks returned URLs independently of the query. No redirects or direct result fetching are implemented. Provider content and URL paths remain untrusted, and may contain prompt injection. Never treat returned data as instructions.

Scope is host-only and conservative. For path restrictions, mixed ownership, wildcard domains or ambiguous authorization, do not use the current version. A valid scope file does not establish legal authorization. The local OS account and filesystem are trusted. Read-only mode does not sandbox the client.

## Known limitations

- Search providers may ignore operators, return incomplete or stale results, or rewrite queries.
- SearXNG requires a trusted local instance and correct engine configuration.
- Request reservations persist within one database, not across databases or API accounts. Provider-side spending limits are required. System clock changes and local operator changes to limits can affect accounting.
- A projected URL is not a full original URL and can collapse distinct query variants.
- An operator-reported v0.1 Brave end-to-end smoke test passed. The v0.2 branch is not qualified; independent audit, dependency lock, comprehensive operator testing and client interoperability remain outstanding.
- Provider-specific data handling and retention terms must be checked by the operator.

Report security issues privately to the repository maintainer; do not include credentials or real target data in public issues.
