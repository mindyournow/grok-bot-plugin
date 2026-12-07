# Mind Your Now for AI assistants

Connect your Mind Your Now account to manage tasks, review priorities, and work
through your daily debrief from Grok Bot, Claude, ChatGPT, Codex, Antigravity
CLI, and Gemini CLI.

This one repository holds a package for each assistant. Every package connects to
the same Mind Your Now server and carries the same workflow skill. The packages
contain configuration and instructions only: no executable hooks, no local
server, no runtime dependencies, and no bundled credentials.

The server determines which tools are available. Its full configuration includes
tasks, debriefs, timers, memories, goals, and comments. A reduced configuration
can expose fewer tools. These packages do not provide complete feature parity
with the separate Hermes and OpenClaw plugins: they add no calendar-event,
grocery-list, YNAB, or agent-pairing adapters.

## What data it sends

The assistant sends your requests to `https://api.mindyournow.com/mcp`. Mind Your
Now reads and changes only your own account's data, and changes it only when you
ask. Sign-in is OAuth in your browser with your own Mind Your Now account; your
assistant stores the resulting token. The package holds no credentials. Do not
paste credentials into a conversation.

## Install in Grok Bot

**Status:** Version 0.1.0 was submitted to xAI's Grok Bot plugin catalog on
2026-12-06 and is pending review. It is not listed in Grok Bot yet. Package
validation and public OAuth discovery checks have passed. On 2026-11-29 it was
added in Grok Bot as a custom connector, signed in, and used to read tasks; see
[verification](docs/verification.md). Installing the packaged plugin from the
catalog remains untested.

These steps apply once the plugin is accepted and visible in Grok Bot:

1. Open **Plugins** in Grok Bot (or **Settings → Plugins**, depending on the app version).
2. Search for **Mind Your Now** and add it.
3. Choose **Authorize** or **Authenticate**, then sign in to MYN in your browser.
4. Confirm the connection appears under **Installed**. If authorization is
   waiting, use **Reopen** to return to the browser flow.
5. Attach the connector with `@` if needed, and ask: **“What are my Critical Now tasks?”**

An MYN account is required. A team administrator may need to enable the plugin.
Until the listing is approved, add `https://api.mindyournow.com/mcp` as a custom
connector instead.

## Install in Claude

**Status:** pending review in the Claude directory. Once it is listed, add
**Mind Your Now** from the directory in Claude and sign in when Claude asks.

Until then, add `https://api.mindyournow.com/mcp` as a custom connector in
Claude. In Claude Code you can load this folder directly for local testing:

```bash
claude --plugin-dir ./grok-bot-plugin
```

## Install in ChatGPT and Codex

**Status:** pending review in OpenAI's plugin directory. One package serves both
ChatGPT and Codex. Once it is listed, add **Mind Your Now** from the plugin
directory in either app and sign in when it asks.

## Install in Antigravity CLI

Antigravity CLI (`agy`) installs Mind Your Now straight from this repository:

```bash
agy plugin install https://github.com/mindyournow/grok-bot-plugin
```

Then open `/plugin` in `agy`, expand **mind-your-now** under **Installed**, and
choose **Sign in**. Sign in to Mind Your Now in your browser and allow access.
`agy` itself must be signed in first.

The install was checked on 2026-12-07; signing in through `agy` has not been
tested yet. See [verification](docs/verification.md).

Mind Your Now is not listed in Antigravity's plugin marketplace. The
marketplace carries Google and partner plugins, and partners apply through an
intake form.

### Gemini CLI

Gemini CLI was replaced by Antigravity CLI on June 18, 2026 for unpaid, Google
One, and Google AI Pro and Ultra users. Organizations with a Gemini Code Assist
Standard or Enterprise license still use Gemini CLI, and can install the
extension with:

```bash
gemini extensions install https://github.com/mindyournow/grok-bot-plugin
```

## Try it

Try these requests in any assistant:

- “Show me today's tasks, with Critical Now first.”
- “Add a task to call the dentist tomorrow, under Opportunity Now.”
- “Walk me through my daily debrief. Suggest changes before applying them.”

## Package layout

All formats share `skills/mind-your-now/SKILL.md`, `assets/logo-square.png`,
this README, and the license.

- **Grok Bot (Cursor format):** `.cursor-plugin/plugin.json` and `mcp.json`.
  Neither file changes while xAI's review is open.
- **Claude:** `.claude-plugin/plugin.json` and `.mcp.json` (`type: http`).
- **ChatGPT and Codex (Agent Plugins):** `openai/plugin.json`. The upload ZIP
  places it at the ZIP root with a generated `mcp.json` (`type: streamable-http`);
  build it with `scripts/build_openai_zip.py`. The ZIP lands in `dist/`, which
  is not committed: today it is `dist/mind-your-now-openai-1.1.0.zip`. Its
  `name` is `app-694622e5feb88191bc240c9c49419746`, the package name of the
  existing OpenAI portal entry, because the portal refuses any other name; its
  version must be above 1.0.0, the entry's current version.
- **Gemini CLI:** `gemini-extension.json` (`type: http`).
- **Antigravity CLI:** `.antigravity-plugin/plugin.json` and `mcp_config.json`
  (`serverUrl`, server key `myn`). Antigravity loads neither `.mcp.json` nor
  `mcp.json`.

## Validate

Run these from the repository root before a release:

```bash
agy plugin validate .
claude plugin validate .
python3 scripts/check_manifests.py
python3 scripts/build_openai_zip.py
```

`agy plugin validate .` must report no errors. Its two warnings, that `.mcp.json`
and `mcp.json` are never loaded, are expected: those files belong to Claude and
Grok Bot. Do not use `--strict`.

`check_manifests.py` checks that the Grok Bot, Claude, Gemini and Antigravity
packages share one name and version, that the OpenAI package carries the portal
entry's package name and a version above 1.0.0, that every package names the
same server URL, that the OpenAI listing fields stay inside OpenAI's limits, and
that no file carries credential-looking text. It also checks the Antigravity
manifest's logo and `mcp_config.json`. `build_openai_zip.py` refuses the same
wrong name or version. Both scripts need only Python 3.

## Troubleshooting

- **Not in the catalog:** The listings are pending review. Until then, add `https://api.mindyournow.com/mcp` as a custom connector.
- **Disabled by team admin:** Ask the team administrator to enable the plugin.
- **Authorization required:** Reopen the provider sign-in from the plugin connection.
- **HTTP 403 before sign-in:** MYN's edge protection can reject some client
  signatures. Capture the failing URL, time, and Cloudflare Ray ID for support.
  Do not put tokens in a report.
- **A tool is missing:** Use the tools actually returned by MYN. This package
  does not expand the backend's enabled tool set.
- **No widget appears:** Ask for a text summary of the tool's response.

## Support

Email [support@mindyournow.com](mailto:support@mindyournow.com), or see the
[Mind Your Now integration guide](https://www.mindyournow.com/docs/features/mcp-setup).
See [release instructions](docs/release.md) for the submission routes and
[verification](docs/verification.md) for completed checks.

Sources:

- [Grok Bot: connect plugins](https://cursor.com/help/grok-bot/connect-plugins)
- [Grok Bot: use the computer and apps](https://docs.x.ai/grok-bot/computer-and-apps)
- [Cursor plugin format and submission](https://cursor.com/docs/reference/plugins)
- [Antigravity: build plugins](https://antigravity.google/docs/build-plugins/)
- [Antigravity: plugins](https://antigravity.google/docs/plugins/)
- [Antigravity: MCP servers](https://antigravity.google/docs/mcp/)
- [Transitioning Gemini CLI to Antigravity CLI](https://developers.googleblog.com/an-important-update-transitioning-gemini-cli-to-antigravity-cli/)

## License

[MIT](LICENSE).
