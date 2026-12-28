#!/usr/bin/env python3
"""Type finished code into the user's nvim pane while they watch, optionally explained aloud. tmux types, not neru.

    type_nvim.py                                         list the panes running nvim
    type_nvim.py --pane %12 code.py /abs/new_file.py     type it, save it, prove it matches
    ... --narration talk.txt [--voice "Aaron (Enhanced)"] [--rate 172]

talk.txt: a line "@5" means "say the following text when line 5 of the code starts". Nothing is sent to other panes.
Exit 0 only if the saved file equals the source. Exit 3 if it refused or stopped.
"""
import argparse, os, re, subprocess, sys, time


def tmux(*a):
    return subprocess.run(["tmux", *a], capture_output=True, text=True)


def stop(msg):
    print("ABORT: " + msg)
    raise SystemExit(3)


def ready(pane):
    return tmux("display-message", "-p", "-t", pane, "#{pane_id} #{pane_current_command} #{pane_in_mode}").stdout.strip() == f"{pane} nvim 0"


def key(pane, *a):
    if tmux("send-keys", "-t", pane, *a).returncode:
        stop("the pane is gone")


def text(pane, s):
    # tmux reads a trailing ; as its own separator, so escape it
    key(pane, "-l", "--", s[:-1] + "\\;" if s.endswith(";") else s)


def enter(pane):
    # Enter is the dangerous key: in a shell it would run the line
    if not ready(pane):
        stop("the pane stopped running nvim, or is in scroll mode")
    key(pane, "Enter")


def ex(pane, cmd):
    key(pane, "Escape"); time.sleep(.3)
    text(pane, ":" + cmd); enter(pane); time.sleep(.3)


def narration(path, lines):
    talk, at = {}, None
    for ln in open(path, encoding="utf-8"):
        m = re.fullmatch(r"@(\d+)\s*", ln)
        if m:
            at = int(m[1])
            if at in talk or not 1 <= at <= lines:
                stop(f"narration mark @{at} is repeated or outside lines 1-{lines}")
            talk[at] = ""
        elif at is not None:
            talk[at] += ln
        elif ln.strip():
            stop("the narration must start with a line such as @1")
    return talk


def main():
    p = argparse.ArgumentParser()
    p.add_argument("source", nargs="?"); p.add_argument("out", nargs="?")
    p.add_argument("--pane"); p.add_argument("--narration")
    p.add_argument("--voice", default="Aaron (Enhanced)"); p.add_argument("--rate", default="172")
    p.add_argument("--delay", type=float, default=.02, help="seconds between characters")
    a = p.parse_args()
    if not (a.pane and a.source and a.out):
        panes = tmux("list-panes", "-a", "-F", "#{pane_current_command}\t#{pane_id}  #{session_name}:#{window_index}  #{pane_current_path}").stdout
        print("\n".join(l.split("\t")[1] for l in panes.splitlines() if l.startswith("nvim\t")) or "no pane is running nvim")
        raise SystemExit(2)
    src = open(a.source, encoding="utf-8", newline="").read()
    if not src.endswith("\n") or "\r" in src:
        stop("the source must use plain newlines and end with one")
    if not re.fullmatch(r"/[\w./+-]+", a.out) or not os.path.isdir(os.path.dirname(a.out)):
        stop("the new file needs an absolute path without spaces, in a folder that exists")
    if os.path.lexists(a.out):
        stop(a.out + " already exists")
    if not ready(a.pane):
        stop("not a ready nvim pane: " + a.pane)
    code = src[:-1].split("\n")
    talk = narration(a.narration, len(code)) if a.narration else {}
    if talk and not any(l.startswith(a.voice + " ") for l in subprocess.run(["say", "-v", "?"], capture_output=True, text=True).stdout.splitlines()):
        stop("voice not installed: " + a.voice)
    voice, spoken = None, True
    try:
        ex(a.pane, "tabedit " + a.out)
        ex(a.pane, "set paste")                      # no auto-indent, auto-pairs or insert mappings
        key(a.pane, "i")
        for n, line in enumerate(code, 1):
            if n > 1:
                enter(a.pane)
            if n in talk:
                if voice:                            # let the last part finish, so they never overlap
                    spoken &= voice.wait() == 0
                voice = subprocess.Popen(["say", "-v", a.voice, "-r", a.rate], stdin=subprocess.PIPE, text=True)
                voice.stdin.write(talk[n]); voice.stdin.close()
            for ch in line:
                text(a.pane, ch); time.sleep(a.delay)
        ex(a.pane, "noautocmd write")                # skips format-on-save, so the check is exact
        for _ in range(20):
            if os.path.exists(a.out) and open(a.out, encoding="utf-8", newline="").read() == src:
                break
            time.sleep(.1)
        else:
            stop("the saved file does not match the source; compare them")
        if voice:
            spoken &= voice.wait() == 0
        print("typed exactly: " + a.out + ("" if spoken else "\n! the voice failed on at least one part"))
    finally:
        if voice and voice.poll() is None:
            voice.terminate()
        if ready(a.pane):
            ex(a.pane, "set nopaste")


main()
