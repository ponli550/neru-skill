# neru-mcp

A thin **stdio MCP server** that wraps the [neru](https://github.com/y3owk1n/neru) CLI, exposing its
macOS GUI-automation verbs as MCP tools. It adds **no capability** the CLI lacks — it's an ergonomics
layer: `mcp__neru__click_xy` instead of `Bash("neru action ...")`, with structured args and returns.

Same engine underneath (the neru daemon on its unix socket). Dependency-free (stdlib only).

## Tools

| Tool | Does |
|------|------|
| `doctor` | preflight: IPC / screen-recording / accessibility status |
| `query_app` | frontmost app bundle_id |
| `focus_app` | `open -a` + poll until the app is frontmost |
| `query_hints` | read clickable elements (`strategy`: axtree\|vision\|segment\|contour); compact `{x,y,role,text}` or `raw` |
| `click_xy` | move mouse to x,y + left-click; optional `require_app` focus guard |
| `feed` | feed keystrokes (`"Cmd+v"`, `"h e l l o Return"`); optional `require_app` |
| `run` | batch neru action strings in one call; optional `require_app` |
| `screenshot` | `screencapture -o -x` to a PNG, returns the path |
| `idle` | exit the current neru mode (release a held keyboard) |
| `crawl_read` | OCR-crawl a scrolling view upward + stitch/dedup to text (`frames`, `scroll_steps`, `min_x`, `app`) |
| `nvim_panes` | list tmux panes running nvim (pane ids to type into) |
| `nvim_type` | type code into a tmux nvim pane, save, verify the file matches exactly (`pane`, `out`, `source`\|`text`, optional narration/voice) |

`crawl_read`, `nvim_panes`, `nvim_type` **shell out to the neru skill's own scripts**
(`crawl.sh`, `stitch.py`, `type_nvim.py`) rather than re-implementing their gotchas — cursor
parking, repeat-stop, paste mode, autopairs, exact-match verify, trailing-`;` escaping.
Set `NERU_SKILL_DIR` if the skill lives elsewhere (default `~/.claude/skills/neru/scripts`).

## Focus guard

`click_xy`, `feed`, `run` take an optional `require_app`. If set and that app isn't frontmost, the call
**aborts without sending keys** — the neru skill's single biggest failure mode (keystrokes landing in the
wrong window) handled server-side.

## Install

Requires the neru daemon running (`neru launch`) and Accessibility + Screen Recording granted.

```sh
claude mcp add neru -s user \
  -e NERU_BIN="$HOME/go/bin/neru" \
  -e NERU_SKILL_DIR="$HOME/.claude/skills/neru/scripts" \
  -- python3 "$HOME/.claude/skills/neru/mcp/server.py"
```

Remove: `claude mcp remove neru -s user`

## Protocol

Newline-delimited JSON-RPC 2.0 over stdin/stdout. Handles `initialize`, `tools/list`, `tools/call`,
`ping`, and the `notifications/initialized` notification. Tool errors return as text content, not
transport errors, so a failed GUI action doesn't kill the session.

## Caveats

- macOS only (neru is effectively macOS-only).
- Retina displays: neru hint coords are in points; a 2× screen needs coordinate care (see the neru skill).
- This wraps, it does not replace, the neru skill's guidance — focus discipline, OCR-garble on code, and
  the "endpoint first, neru last" rule still apply.
