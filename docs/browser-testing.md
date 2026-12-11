# Browser testing with Playwright MCP

This kit ships an optional MCP server config that lets MCP clients such as Claude Code, VS Code Copilot and Cursor
drive a real browser: navigate pages, click, fill forms, take screenshots, and read page
snapshots. It uses [Playwright MCP](https://github.com/microsoft/playwright-mcp)
(Apache-2.0, Microsoft), which runs a local Chromium via Playwright. No Chrome extension
is required.

## What it gives the agent

- `browser_navigate`, `browser_click`, `browser_type`, `browser_fill_form`, `browser_press_key`
- `browser_snapshot` (accessibility tree with element refs), `browser_take_screenshot`
- `browser_console_messages`, `browser_network_requests`, `browser_evaluate`
- Tab management, file upload, dialogs, drag and drop

## Install

Add the server to your MCP client (e.g. Claude Code):

```
claude mcp add --scope user playwright -- npx @playwright/mcp@latest
```

Or merge `templates/mcp/browser-testing.json` into your MCP client config manually.

For VS Code Copilot, the repo ships `.vscode/mcp.json` — open this repo's folder in VS Code
and the playwright server is offered automatically (approve the prompt once).

First run downloads the package via `npx`. If Chromium is missing, install it once:

```
npx playwright install chromium
```

## Verify

Start your agent and ask it to navigate to a page and take a snapshot. Or test the server
directly over stdio (JSON-RPC): send `initialize`, then a `tools/call` to
`browser_navigate`, then `browser_snapshot`.

## Customise

Common flags (see `npx @playwright/mcp@latest --help`):

- `--browser=chromium|firefox|webkit` — pick the engine.
- `--headless` — run without a visible window.
- `--viewport-size=1280,720` — fixed viewport.
- `--allowed-origins` — restrict which origins the browser may request.
- `--user-data-dir <path>` — persistent profile; logins survive between runs.
- `--extension` — attach to your real Chrome/Edge via the Playwright Extension.

To reuse your existing Chrome profile and logins, use the Chrome extension route instead:
install the "Playwright Extension" Chrome extension (from the Chrome Web Store, published
by the Playwright team) and run the server with `--extension`. That connects to a browser
you already control, with your real logins, rather than launching a fresh one. Add
`--profile-dir-name "Profile 1"` to target a non-default Chrome profile.

Alternative: a persistent dedicated profile with `--user-data-dir <path>`. Log in once
inside that browser and the session persists across runs:

```
npx @playwright/mcp@latest --user-data-dir=~/.zagent-browser-profile
```

Do not point `--user-data-dir` at your real Chrome profile directory while Chrome is
running: Chrome locks its profile and the connection will fail. The extension route is
the safe way to use your actual logged-in browser.

## Security notes

- The browser runs with your user permissions and can reach any site.
- Do not point it at authenticated sessions you do not intend to automate.
- `browser_evaluate` and `browser_run_code_unsafe` execute arbitrary code in the page;
  keep them out of unattended workflows.