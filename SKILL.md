---
name: neru
description: >-
  Drive macOS GUI apps that have NO API, with neru (desktop accessibility + OCR + key/mouse
  injection). Use when a step is GUI-only and there is no HTTP endpoint to curl/XHR: focus an
  app, click a button/link/tab, read on-screen text from a native/Catalyst/Electron app whose
  accessibility tree is empty (WhatsApp, Notes, Finder, System Settings), scroll-crawl a long
  view and reassemble it, switch Safari tabs, type/paste into a field, or read a page in the
  user's real logged-in browser. Triggers: "click X in the app", "read the messages/screen",
  "drive Safari/WhatsApp", "automate this desktop app", "draw/sketch this with neru", "3D mesh with neru",
  "design a banner/poster with neru", "3D banner", "draw in Inkscape", "put this in my Canva",
  "test my local web app like a user", "type code in nvim while I watch", "narrate the code", "it's GUI-only / no API". NOT for
  anything with a URL or endpoint — fetch that instead; neru is the last resort for pixels.
---

# neru — desktop GUI automation (macOS)

neru clicks, types, scrolls and reads the **real screen** by the accessibility tree and OCR.
It is the tool of last resort: slow, serial, and it moves the user's actual cursor.

## THE ONE RULE (read first)

```
Has an endpoint (URL / API / same-origin XHR)?  → curl / fetch it. NOT neru.
Truly GUI-only (native app, no API, a button)?  → neru.
```
Reasons this matters, proven repeatedly:
- **One cursor, one focus.** neru is strictly serial — it cannot drive two things at once, and it
  ties up the user's screen. Endpoints parallelize for free; neru never will.
- **OCR garbles code, filenames and URLs.** It misreads `leaky`→`leaks`, mangles `p64`/`0x40403c`.
  The moment content has a URL behind it, `curl` returns exact bytes — always prefer it.
- neru earns its keep ONLY for: a native app with no API, a `<canvas>`, or the user's real
  logged-in browser session where you must act as that session.

## MCP tools vs the CLI (how to issue commands)

If `mcp__neru__*` tools are present in this session, **prefer them over the `neru …` Bash
examples below** — same engine (the daemon), but structured args, no shell-quoting of shifted
keys, and a server-side focus guard. The examples in this file translate 1:1:

| This file's CLI | MCP tool |
|---|---|
| `neru query app` | `mcp__neru__query_app` |
| `neru query hints --json` | `mcp__neru__query_hints` ({strategy, raw}) |
| `move_mouse`+`left_click` at x,y | `mcp__neru__click_xy` ({x, y, require_app}) |
| `neru action feed …` | `mcp__neru__feed` ({keys, require_app}) |
| `neru run …` | `mcp__neru__run` ({actions[], require_app}) |
| `focus.sh "App"` | `mcp__neru__focus_app` ({app}) |
| `screencapture` | `mcp__neru__screenshot` ({path}) |
| `neru idle` | `mcp__neru__idle` |
| `crawl.sh` + `stitch.py` | `mcp__neru__crawl_read` ({app, frames, scroll_steps, min_x}) |
| `type_nvim.py` (list / type) | `mcp__neru__nvim_panes` / `mcp__neru__nvim_type` |

Pass `require_app` on `click_xy`/`feed`/`run` so the tool verifies focus and aborts rather than
firing keys into the wrong window. **This changes only HOW you issue a step, never the judgment
in this file** — endpoint-first, Retina ÷2, OCR garbles code, crawl a static view, park the cursor
in-window. The tools carry none of that; you still read it here. If the tools are absent, use the
CLI examples as written. Source + registration: `mcp/` in this skill repo (`~/.claude/skills/neru/mcp/`).

## Pick the guide

Read the matching guide before starting. This file covers driving apps. The guides hold everything else.

| Task | Read | Tool |
|---|---|---|
| Click, read or scroll an app | this file | `focus.sh`, `click.sh`, `click_xy.sh`, `crawl.sh`, `stitch.py`, `safari.sh` |
| Draw, sketch, animate, make a game | `references/drawing.md` | `pen.py`, in `~/Projects/Hobby/neru-aerial/art/` |
| Anything meant to look good, or "directed prompt" | `references/directed-prompt.md` first | |
| 3D model or mesh, or finer lines | `references/mesh.md` | `pen.py`, `whale_mesh.py` |
| Banner or poster, print file, Inkscape, Blender render, Canva | `references/design.md` | `print_draw.py`, `scene3d_valorant.py`, in `~/Projects/Hobby/neru-canva/` |
| Test a local web app like a visitor | `references/testing.md` | `webuser.py` |
| Type code in nvim to watch or hear | `references/typing.md` | `type_nvim.py` (tmux and `say`, not neru) |

True for all of them:
- **Say who did what.** neru moves the mouse and presses keys. Code plans, colours, shades, animates and writes.
- **Tell the user before taking the mouse**, and for how long. Run `"$N" idle` at the end.
- **Check the result itself**, by reading the screen, the file or a screenshot. A zero exit only means it was sent.
- **Draw only on a page you made**, never across a real app or site.

## Preflight (run once per session before using neru)

```sh
N="$HOME/go/bin/neru"                      # not on the non-interactive PATH; use absolute
tmux has-session -t neru 2>/dev/null || tmux new-session -d -s neru "$N launch"
"$N" doctor 2>&1 | grep -iE 'ipc_endpoint|screen_recording|❌'
"$N" agent-guide                           # what this build accepts; read it before guessing a flag
```
- `ipc_endpoint ✅` = daemon up. The tmux line starts it if needed (first ever run pops a GUI
  "Create Config" dialog the user must click once).
- `screen_recording ok` = OCR (`--strategy vision`) works. Accessibility must also be granted
  (System Settings → Privacy & Security). You cannot grant these from the shell — ask the user.
- `ERR_NOT_RUNNING` can also mean the user paused neru. Ask before running `"$N" start`.
- Binary came from `go install github.com/y3owk1n/neru/v2/cmd/neru@latest` (needs Go).

## Core moves (exact commands)

Helper scripts live in this skill's `scripts/` dir. `N="$HOME/go/bin/neru"`.

**Focus an app:**
```sh
sh scripts/focus.sh "WhatsApp"      # open -a, then waits until it is frontmost; exit 3 if it never is
```
neru acts on the **frontmost** window. The script feeds no keys. Never focus through Spotlight
(`feed Cmd+Space` + typing): when Spotlight does not open, the name and `Return` are typed into the
user's terminal. `feed Cmd+Tab` only toggles app↔terminal, so do not use it either.

**Verify focus BEFORE feeding any keys (critical):**
```sh
case "$("$N" query app 2>&1 | head -1)" in *WhatsApp*) ;; *) echo "ABORT"; exit 3 ;; esac
```
The terminal reclaims frontmost between calls. If you feed `Cmd+V`/`Return` while the terminal is
front, the keystrokes land in your shell/editor (e.g. pasted into nvim as normal-mode commands).
**Never feed keys without re-asserting + verifying focus first.** Re-focus at the start of each call.

**Read clickable targets (fast, structured):**
```sh
"$N" query hints --json        # role/label/x/y of buttons, links, fields via the accessibility tree
```
Catalyst/Electron apps (WhatsApp, etc.) often return unlabeled buttons and NO text — then use OCR:

**Read on-screen text (OCR — needs Screen Recording):**
```sh
"$N" query hints --strategy vision --json      # OCR'd elements; text is in .title (NOT .text), coords .x/.y
```
The OCR string is in a hint's **`.title`** (also `.value`/`.description`) — **not `.text`** (that key is
empty; filtering on it returns nothing).

**Click an element — two ways; coordinate-click is the reliable one on a 1:1 display:**
```sh
sh scripts/click.sh "Submit"       # A) snap by OCR text  (convenient, but DIES on OCR garble)
sh scripts/click_xy.sh 840 460     # B) coordinate click at a hint's x,y  (reliable fallback)
```
- `snap --text` fails whenever OCR misreads the label (it read `intelligence` as `intlligence` and missed).
  When snap misses, read the hints JSON, pick the target line's `.x/.y`, and **`click_xy.sh`** it.
- On a **1:1 display** (verified on this Mac — check with `neru query displays`), a vision hint's `x,y`
  can be clicked directly with `move_mouse`+`left_click`. If the window isn't at the screen's top-left,
  add the window `Position` from `query window` to the hint coords.
- On a **Retina (2×) display**, hint coords are backing-store pixels ≈ 2× points; divide by the backing
  scale before `move_mouse`, or use `snap` and accept its OCR-garble fragility.

**Read a long / scrolling view (crawl + stitch):**
```sh
DIR=<session scratchpad>/crawl      # crawl.sh clears old frames here, and refuses a folder with other files
sh scripts/focus.sh "WhatsApp" || exit 3
sh scripts/crawl.sh "$DIR" 12 280          # OCR → scroll_up → ×12, frames to "$DIR"
python3 -I scripts/stitch.py "$DIR" 300    # dedup overlapping frames; min-x=300 drops a left sidebar
```
**Park the cursor INSIDE the window bounds or `scroll_*` silently no-ops** — an off-window park scrolls
nothing and you get the *same OCR frame every time*. Two identical consecutive frames = the scroll didn't
move (off-window park, or end of content); `crawl.sh` parks at 65%-width/mid-height and stops on a repeat.
Autoplaying video defeats OCR crawling — every frame differs for the wrong reason (the video, not scroll),
so links truncate and headers duplicate; crawl a *static* view (a profile), not a video-heavy feed.

**Type / paste into the focused field:**
```sh
printf '%s' "the text" | pbcopy
"$N" action feed Cmd+v >/dev/null 2>&1          # paste  (only after verifying focus!)
# or type: "$N" action feed h e l l o Return
```
For symbols and capitals, feed `Shift+<plain key>`: `"` is `Shift+'`, `(` is `Shift+9`, `A` is `Shift+a`. A bare `"` or
`(` silently drops the rest of that call, so paste when you can. Never feed keys to a terminal or nvim.

**Open a page in the user's Safari:** `sh scripts/safari.sh "https://example.com"` opens a new tab and
exits 3 unless Safari is frontmost. It feeds no keys. Tell the user about tabs you leave open.

## Beyond the basics

This list is a starting point. `neru agent-guide` and `neru describe --json` describe the installed
build, so trust them over this file.

**Click and prove it:**
```sh
"$N" action snap --strategy vision --text "Save" && "$N" action left_click   # snap fails → no click
```
Then read the screen again and check the change.

**Pick a hint strategy** (`--strategy`, on `hints`, `query hints` and `action snap`):

| Strategy  | Use for                                        | Text to match? |
| --------- | ---------------------------------------------- | -------------- |
| `axtree`  | Native apps, Safari. The default, and exact    | yes            |
| `vision`  | Terminals, Catalyst/Electron, blank a11y trees | yes (OCR)      |
| `segment` | Controls with no text, or drawn over a picture | no             |
| `contour` | Icons and buttons, when `segment` misses them  | no             |

Add `--capture-scope screen` to include notifications and neighbouring windows.

**Several steps as one unit** (no gap for the terminal to retake focus):
```sh
"$N" run --stop-on-error "action move_mouse --x 640 --y 500" "action left_click" "action sleep 0.3"
```
Raise the 10 s limit for long sequences: `"$N" --timeout 60 run ...`.

**Drive a mode without touching the app:** `"$N" action feed --mode <key>` sends the key to neru's
open mode instead of the OS. Use it to test modes and bindings. Always finish with `"$N" idle`,
because an open mode holds the user's keyboard.

**Hand the choice to the user:** `"$N" hints --action left_click` labels the targets and lets them pick.
Without `--action`, choosing a label only moves the pointer. `hints --targets -` labels targets you
supply, as JSON in the shape `query hints --json` prints. Labels go stale once the screen changes.

**`neru vim`** puts vim motions over any app's text, for the user. Its edits click and type into that
app, so never use them over a terminal or Neovim.

## The user's setup

- `Cmd+;` in any app, or `<leader>m` in nvim-dev, opens a menu: `h` click, `H` right-click, `g` grid
  click, `s` scroll, `v` vim, `q` quit. It is `[modes.menu]` in `~/.config/neru/config.toml`.
- To change that config: copy it to a timestamped backup, edit a copy, run
  `"$N" --config <copy> config validate`, install it, then `"$N" config reload`. A broken file costs
  the user every hotkey. Avoid `config set`: it writes `config.override.toml`, which silently
  outranks later edits to `config.toml`.
- In a mode's hotkey table a bare key beats everything, so binding `Space` in vim or hints would
  swallow the spaces typed into a search.

## Gotchas (each cost real debugging)

- **Verify focus before every key feed** (above). The single biggest failure mode.
- **OCR quality:** good on English/Latin + Malay; garbles stylized text, emoji, and code. Romanization-
  aware (handles Arabic/Cyrillic). Never trust it for filenames, URLs or source — fetch those.
- **Catalyst/Electron a11y is blank** → `--strategy vision` (OCR) is the only read path.
- **Serial only.** To go "faster" do MORE per focus grab (one focus → crawl 20 frames), not parallel.
- **Linux/Wayland:** neru needs a display + AT-SPI + an injector; on a headless server it has nothing
  to drive, and GNOME/Wayland blocks input injection + capture (would need ydotool + portals). Treat
  neru as macOS-only in practice.
- **After a page change, wait about 2 s before the next click.** A new URL does not mean the page is
  ready, and early clicks are silently ignored. Confirm each click by the URL or the screen.
- **Match button names exactly and limit them to a region.** A "starts with Follow" match hit the
  "Following" tab. On social sites a loose match can follow, like or post.
- **Lists cut long names, and the cut moves** with badges and times ("CyberFox Training P…", later
  "CyberFox Trainin…"), so `snap --text` can miss a row that is on screen. Match a cut name as a prefix.
  Then confirm the header of what opened. `~/.config/neru/wa_group.sh` does this for WhatsApp chats.
- **Start list searches with `action go_top`.** An earlier run may have left the list far down.
- **Privacy:** hints and crawl frames hold whatever is on screen, private chats included. Keep them in the
  session scratchpad, delete them when done, and never send them anywhere the user did not ask for.
- **Opening a chat can mark it as read.** Say so.
- **Irreversible / outward actions:** neru moves the real cursor and acts as the live session. Do NOT
  put neru in a tight loop, on a submit/pay/send/delete path, or on social-media posting. Read-only and
  reversible by default; confirm anything outward-facing with the user first. Never automate actions
  that violate an app/site's terms (e.g. scripted posting) — the tool does not launder that.

## If neru is missing

```sh
command -v go >/dev/null || echo "need Go first"
go install github.com/y3owk1n/neru/v2/cmd/neru@latest     # builds ~/go/bin/neru
~/go/bin/neru launch   # first run: click "Create Config" in the dialog; grant Accessibility + Screen Recording
```
