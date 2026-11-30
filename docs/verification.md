# Candidate verification

Package and endpoint checks ran on 2026-09-09 UTC. An in-app run against
production ran on 2026-11-29.

| Check | Result |
| --- | --- |
| Cursor template validator | Passed: manifest, component paths, logo, and skill frontmatter |
| Skill frontmatter validator | Passed |
| MCP configuration | Valid JSON; one HTTPS remote endpoint; no credentials or executable server |
| OAuth authorization metadata | HTTP 200; authorization, token, registration, and refresh support advertised; S256 PKCE advertised |
| Protected-resource metadata at `/.well-known/oauth-protected-resource/mcp` | HTTP 200; identifies MYN's authorization server |
| Unauthenticated `GET /mcp` | HTTP 401 with a `WWW-Authenticate` resource-metadata URL |
| Unauthenticated MCP `initialize` request | HTTP 401 with the same discovery challenge; JSON body reports `unauthorized` |
| Grok Bot catalog installation | Not tested; no listing or preview access yet |
| Custom connector installation, browser login and authenticated tool use in Grok Bot | Passed on 2026-11-29; see "In-app run" below |
| Token refresh, account isolation, and revocation in Grok Bot | Not tested |

The Cursor check used the unmodified
[official template validator](https://github.com/cursor/plugin-template/blob/main/scripts/validate-template.mjs),
downloaded on 2026-09-09. The validator expects a marketplace, so the single
plugin was referenced from a temporary one-entry marketplace outside this
repository. That wrapper was only a validation fixture; this package remains
a single plugin. The only warning was the absence of optional hooks, which
this package does not use. The validator checks structure, not catalog approval.

The MCP initialization probe used protocol version `2025-06-18`, JSON-RPC
method `initialize`, and no credentials. It did not invoke any account tools
or register an OAuth client. Protocol negotiation after authentication has
not been tested.

## In-app run

Run on 2026-11-29 at 19:46 to 19:49 US Eastern time (2026-11-30 00:46 to
00:49 UTC), in the Grok Bot desktop app on Linux, against the production
server `https://api.mindyournow.com/mcp` with a real Mind Your Now account.

| Step | Result |
| --- | --- |
| Search the catalog in **Connect apps** for "Mind Your Now" | No results; the plugin is not listed |
| **Connect apps → Add a custom connector**, type **Remote HTTPS**, Server URL `https://api.mindyournow.com/mcp`, headers and Client ID empty, **Add plugin** | Added; the plugin list shows **Mind Your Now, 1 connector** with a **Connect** button |
| **Connect** | The browser opened Mind Your Now's consent page, already signed in |
| **Allow** on the consent page | The browser showed "Mind Your Now connected"; Grok Bot showed **Connected** |
| Prompt in a bot chat: list my Critical Now tasks through the connector | Grok Bot called the `queryTasks` tool with `priority: CRITICAL` and `completed: false` and listed the account's open Critical Now tasks |

No API key was entered at any step, and no edge rejection (Cloudflare error
1010 or HTTP 403) occurred.

Two things a user will notice:

- The consent page names the client **Cursor**, not Grok Bot, and says the
  browser returns to `www.cursor.com`. Grok Bot registers its OAuth client
  under that name.
- **Added** does not mean signed in. The connector shows **Connect** until
  the consent page is allowed.

This run installed the connector by URL. It does not cover installing the
packaged plugin (the manifest and the skill in this repository) from the
catalog.

## Edge protection observation

Requests made with Python's default urllib client received Cloudflare error
1010 (`browser_signature_banned`). Curl requests to the same public endpoints
succeeded or returned the expected HTTP 401 authentication challenge. This
distinguishes an edge client-signature rejection from a missing OAuth endpoint.
Grok Bot's network path passed without an edge rejection in the 2026-11-29
in-app run. No edge rules were changed.

## Release boundary

The package is prepared in Cursor's documented plugin format for submission
targeting Grok Bot. Its source is published at
https://github.com/mindyournow/grok-bot-plugin. It has not been submitted to or
accepted into a catalog, or certified as compatible with Grok Bot. Follow
[release instructions](release.md) before claiming user installation is available.
