#!/usr/bin/env python3
"""neru-mcp: a thin stdio MCP server wrapping the neru CLI.

Exposes neru's GUI-automation verbs (focus, query, click, feed, run, screenshot)
as MCP tools so an agent can drive macOS without hand-rolling `neru ...` shell
lines. It is a convenience layer over the same daemon the CLI talks to — it adds
no capability the CLI lacks.

Transport: newline-delimited JSON-RPC 2.0 over stdin/stdout. No third-party deps.

Environment:
  NERU_BIN   path to the neru binary (default ~/go/bin/neru)
"""
import json
import os
import subprocess
import sys
import tempfile
import time

NERU = os.environ.get("NERU_BIN", os.path.expanduser("~/go/bin/neru"))
SERVER_NAME = "neru"
SERVER_VERSION = "0.1.0"
DEFAULT_PROTOCOL = "2025-06-18"

# ---- neru invocation helpers ------------------------------------------------


def _run(args, timeout=30):
    """Run `neru <args...>` with no shell. Returns (rc, stdout, stderr)."""
    try:
        p = subprocess.run(
            [NERU, *args],
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        return p.returncode, p.stdout, p.stderr
    except subprocess.TimeoutExpired:
        return 124, "", f"timeout after {timeout}s running: neru {' '.join(args)}"
    except FileNotFoundError:
        return 127, "", f"neru binary not found at {NERU} (set NERU_BIN)"


def _front_app():
    rc, out, _ = _run(["query", "app"], timeout=10)
    return out.strip() if rc == 0 else ""


def _compact_hints(raw_json, strategy):
    """Parse hints JSON, keep elements that carry text or a clickable role."""
    try:
        d = json.loads(raw_json)
    except Exception:
        return raw_json  # hand back whatever neru printed
    rows = []
    for h in d.get("hints", []):
        text = (h.get("title") or h.get("label") or h.get("value")
                or h.get("description") or "").strip()
        role = h.get("role", "")
        if text or role in ("AXButton", "AXLink", "button", "image", "AXImage",
                            "AXTextField", "AXComboBox", "AXPopUpButton"):
            rows.append({"x": h.get("x"), "y": h.get("y"),
                         "role": role, "text": text[:80]})
    return {"strategy": strategy, "count": len(rows), "hints": rows}

# ---- tool implementations ---------------------------------------------------


def t_doctor(_):
    rc, out, err = _run(["doctor"], timeout=15)
    keep = [l for l in (out + err).splitlines()
            if any(k in l.lower() for k in
                   ("ipc_endpoint", "screen_recording", "accessibility", "❌", "✅"))]
    return "\n".join(keep) or (out + err)[:2000] or f"rc={rc}"


def t_query_app(_):
    return _front_app() or "(no frontmost app reported)"


def t_focus_app(a):
    app = a["app"]
    subprocess.run(["open", "-a", app], capture_output=True)
    deadline = time.time() + 8
    while time.time() < deadline:
        if app.lower() in _front_app().lower():
            return f"focused: {app}"
        time.sleep(0.4)
    return f"ABORT: {app} never became frontmost (front={_front_app()})"


def _guard(a):
    """Optional focus guard: if require_app set, verify before acting."""
    want = a.get("require_app")
    if want and want.lower() not in _front_app().lower():
        return f"ABORT: {want} not frontmost (front={_front_app()}); nothing sent"
    return None


def t_query_hints(a):
    strategy = a.get("strategy", "axtree")
    args = ["query", "hints", "--json", "--strategy", strategy]
    if a.get("capture_scope"):
        args += ["--capture-scope", a["capture_scope"]]
    rc, out, err = _run(args, timeout=25)
    if rc != 0:
        return f"rc={rc} err={err.strip()[:300]}"
    if a.get("raw"):
        return out[:60000]
    return json.dumps(_compact_hints(out, strategy))[:60000]


def t_click_xy(a):
    g = _guard(a)
    if g:
        return g
    x, y = int(a["x"]), int(a["y"])
    rc, out, err = _run(["--timeout", "20", "run", "--stop-on-error",
                         f"action move_mouse --x {x} --y {y}",
                         "action left_click"], timeout=25)
    return "clicked" if rc == 0 else f"rc={rc} err={err.strip()[:300]}"


def t_feed(a):
    g = _guard(a)
    if g:
        return g
    keys = a["keys"].split()
    rc, out, err = _run(["action", "feed", *keys], timeout=20)
    return "fed" if rc == 0 else f"rc={rc} err={err.strip()[:300]}"


def t_run(a):
    g = _guard(a)
    if g:
        return g
    actions = a["actions"]
    if not isinstance(actions, list):
        return "error: actions must be a list of action strings"
    rc, out, err = _run(["--timeout", str(a.get("timeout", 30)),
                         "run", "--stop-on-error", *actions],
                        timeout=a.get("timeout", 30) + 5)
    return (out.strip() or "ok") if rc == 0 else f"rc={rc} err={err.strip()[:400]}"


def t_screenshot(a):
    path = a.get("path") or tempfile.mkstemp(prefix="neru_", suffix=".png")[1]
    p = subprocess.run(["screencapture", "-o", "-x", path], capture_output=True)
    if p.returncode != 0:
        return f"screencapture failed: {p.stderr.decode()[:200]}"
    sz = os.path.getsize(path) if os.path.exists(path) else 0
    return f"saved: {path} ({sz} bytes)"


def t_idle(_):
    rc, out, err = _run(["idle"], timeout=10)
    return "idle" if rc == 0 else f"rc={rc} {err.strip()[:200]}"


# ---- wrapped skill scripts (crawl+stitch, nvim typing) ----------------------
# These shell out to the neru skill's battle-tested scripts rather than
# re-implementing their gotchas (cursor parking, repeat-stop, paste mode,
# autopairs, exact-match verify, trailing-';' escaping).

SKILL_DIR = os.path.expanduser(
    os.environ.get("NERU_SKILL_DIR", "~/.claude/skills/neru/scripts"))


def _sh(cmd, timeout=90):
    """Run a non-neru command (sh/python3) with NERU exported for the scripts."""
    env = dict(os.environ)
    env["NERU"] = NERU
    try:
        p = subprocess.run(cmd, capture_output=True, text=True,
                           timeout=timeout, env=env)
        return p.returncode, p.stdout, p.stderr
    except subprocess.TimeoutExpired:
        return 124, "", f"timeout after {timeout}s"
    except FileNotFoundError as e:
        return 127, "", str(e)


def t_crawl_read(a):
    if a.get("app"):
        r = t_focus_app({"app": a["app"]})
        if r.startswith("ABORT"):
            return r
    frames = int(a.get("frames", 8))
    steps = int(a.get("scroll_steps", 280))
    minx = int(a.get("min_x", 0))
    d = tempfile.mkdtemp(prefix="neru_crawl_")
    rc, out, err = _sh(["sh", os.path.join(SKILL_DIR, "crawl.sh"),
                        d, str(frames), str(steps)], timeout=frames * 6 + 30)
    blob = (out + err).strip()
    note = blob.splitlines()[-1] if blob else f"rc={rc}"
    _rc2, sout, serr = _sh(["python3", "-I", os.path.join(SKILL_DIR, "stitch.py"),
                            d, str(minx)], timeout=30)
    text = sout.strip()
    return f"[{note}]\n{text}" if text else f"[{note}] (no text; {serr.strip()[:200]})"


def t_nvim_panes(_):
    rc, out, err = _sh(["python3", "-I", os.path.join(SKILL_DIR, "type_nvim.py")],
                       timeout=15)
    return out.strip() or err.strip() or "(no nvim panes)"


def t_nvim_type(a):
    pane, out_path = a["pane"], a["out"]
    src, tmp = a.get("source"), None
    if not src:
        txt = a.get("text")
        if txt is None:
            return "error: provide source (file path) or text (inline)"
        if "\r" in txt:
            txt = txt.replace("\r", "")
        if not txt.endswith("\n"):
            txt += "\n"
        fd, tmp = tempfile.mkstemp(prefix="neru_nvim_", suffix=".txt")
        with os.fdopen(fd, "w") as f:
            f.write(txt)
        src = tmp
    args = ["python3", "-I", os.path.join(SKILL_DIR, "type_nvim.py"),
            "--pane", pane, src, out_path]
    for flag, key in (("--narration", "narration"), ("--voice", "voice"),
                      ("--rate", "rate"), ("--delay", "delay")):
        if a.get(key) is not None:
            args += [flag, str(a[key])]
    rc, sout, serr = _sh(args, timeout=a.get("timeout", 300))
    if tmp:
        try:
            os.unlink(tmp)
        except OSError:
            pass
    return (sout + serr).strip() or f"rc={rc}"


TOOLS = {
    "doctor": (t_doctor, "neru preflight: IPC/screen-recording/accessibility status.",
               {"type": "object", "properties": {}}),
    "query_app": (t_query_app, "Return the frontmost app (bundle_id).",
                  {"type": "object", "properties": {}}),
    "focus_app": (t_focus_app, "Bring an app to the front (open -a + poll until frontmost).",
                  {"type": "object", "properties": {"app": {"type": "string"}},
                   "required": ["app"]}),
    "query_hints": (t_query_hints,
                    "Read clickable elements. strategy: axtree|vision|segment|contour. "
                    "Returns compact {x,y,role,text}; set raw=true for full JSON.",
                    {"type": "object", "properties": {
                        "strategy": {"type": "string"},
                        "capture_scope": {"type": "string"},
                        "raw": {"type": "boolean"}}}),
    "click_xy": (t_click_xy,
                 "Move the mouse to x,y and left-click. Pass require_app to abort "
                 "unless that app is frontmost (focus guard).",
                 {"type": "object", "properties": {
                     "x": {"type": "number"}, "y": {"type": "number"},
                     "require_app": {"type": "string"}},
                  "required": ["x", "y"]}),
    "feed": (t_feed,
             "Feed keystrokes to the frontmost window, e.g. 'Cmd+v' or 'h e l l o Return'. "
             "Pass require_app to guard focus first.",
             {"type": "object", "properties": {
                 "keys": {"type": "string"}, "require_app": {"type": "string"}},
              "required": ["keys"]}),
    "run": (t_run,
            "Run a sequence of neru action strings in one call, e.g. "
            "[\"action move_mouse --x 100 --y 200\", \"action left_click\"]. "
            "Pass require_app to guard focus.",
            {"type": "object", "properties": {
                "actions": {"type": "array", "items": {"type": "string"}},
                "timeout": {"type": "number"},
                "require_app": {"type": "string"}},
             "required": ["actions"]}),
    "screenshot": (t_screenshot,
                   "Capture the screen to a PNG (screencapture -o -x). Returns the path. "
                   "Pass path to choose the file.",
                   {"type": "object", "properties": {"path": {"type": "string"}}}),
    "idle": (t_idle, "Exit the current neru navigation mode (release a held keyboard).",
             {"type": "object", "properties": {}}),
    "crawl_read": (t_crawl_read,
                   "OCR-crawl the FOCUSED window's scrollback upward and return the stitched, "
                   "deduped text. frames (default 8), scroll_steps (280), min_x drops a left "
                   "sidebar column, app focuses it first. Crawl a STATIC view (video defeats it).",
                   {"type": "object", "properties": {
                       "app": {"type": "string"},
                       "frames": {"type": "number"},
                       "scroll_steps": {"type": "number"},
                       "min_x": {"type": "number"}}}),
    "nvim_panes": (t_nvim_panes,
                   "List tmux panes currently running nvim (gives the pane ids to type into).",
                   {"type": "object", "properties": {}}),
    "nvim_type": (t_nvim_type,
                  "Type code into a tmux nvim pane (via tmux send-keys), save, and verify the "
                  "saved file matches EXACTLY. pane e.g. %12; out must be absolute, spaceless, and "
                  "not yet exist; give source (file path) OR text (inline). Optional narration "
                  "file + voice/rate to explain aloud while it types.",
                  {"type": "object", "properties": {
                      "pane": {"type": "string"}, "out": {"type": "string"},
                      "source": {"type": "string"}, "text": {"type": "string"},
                      "narration": {"type": "string"}, "voice": {"type": "string"},
                      "rate": {"type": "number"}, "delay": {"type": "number"},
                      "timeout": {"type": "number"}},
                   "required": ["pane", "out"]}),
}

# ---- JSON-RPC plumbing ------------------------------------------------------


def _send(obj):
    sys.stdout.write(json.dumps(obj) + "\n")
    sys.stdout.flush()


def _result(rid, result):
    _send({"jsonrpc": "2.0", "id": rid, "result": result})


def _error(rid, code, message):
    _send({"jsonrpc": "2.0", "id": rid, "error": {"code": code, "message": message}})


def handle(msg):
    method = msg.get("method")
    rid = msg.get("id")
    is_notification = "id" not in msg

    if method == "initialize":
        proto = (msg.get("params") or {}).get("protocolVersion", DEFAULT_PROTOCOL)
        _result(rid, {
            "protocolVersion": proto,
            "capabilities": {"tools": {}},
            "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
        })
        return
    if method in ("notifications/initialized", "initialized"):
        return  # notification, no reply
    if method == "ping":
        _result(rid, {})
        return
    if method == "tools/list":
        _result(rid, {"tools": [
            {"name": n, "description": desc, "inputSchema": schema}
            for n, (_fn, desc, schema) in TOOLS.items()
        ]})
        return
    if method == "tools/call":
        params = msg.get("params") or {}
        name = params.get("name")
        args = params.get("arguments") or {}
        entry = TOOLS.get(name)
        if not entry:
            _error(rid, -32601, f"unknown tool: {name}")
            return
        try:
            text = entry[0](args)
        except Exception as e:  # surface tool errors as content, not transport errors
            text = f"error: {type(e).__name__}: {e}"
        _result(rid, {"content": [{"type": "text", "text": str(text)}]})
        return

    if not is_notification:
        _error(rid, -32601, f"method not found: {method}")


def main():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            continue
        try:
            handle(msg)
        except Exception as e:
            if "id" in msg:
                _error(msg.get("id"), -32603, f"internal error: {e}")


if __name__ == "__main__":
    main()
