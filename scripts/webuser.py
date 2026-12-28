"""Use a LOCAL web page the way a person does: neru moves the real mouse and keyboard, JavaScript only reads the page.

    import sys; sys.path.insert(0, "/Users/irfanali/.claude/skills/neru/scripts")
    from webuser import visit
    with visit("http://127.0.0.1:5173/", width=1400) as u:
        u.tap("Check this item"); u.field("textarea", "some text"); print(u.state()); u.shot("/abs/path/1.png")

Refuses any host but localhost. On exit it closes its own tab, restores the window size and stops neru.
"""
import json, os, re, subprocess, time
from urllib.parse import urlparse

N = os.path.expanduser("~/go/bin/neru")
FIND = """(()=>{const w=%s,k=%d,vis=e=>{const r=e.getBoundingClientRect();return r.width>0&&r.height>0&&getComputedStyle(e).visibility!=='hidden'};
const n=e=>(e.getAttribute('aria-label')||e.innerText||e.value||e.placeholder||'').toLowerCase().trim().replace(/\\s+/g,' ');
const a=[...document.querySelectorAll('a,button,input,textarea,select,summary,label,[role=button],[role=tab]')].filter(vis);
const e=a.filter(e=>n(e)===w).concat(a.filter(e=>n(e)!==w&&n(e).startsWith(w)))[k];if(!e)return null;%s})()"""
SPOT = """const r=e.getBoundingClientRect(),x=r.x+Math.min(r.width/2,300),y=r.y+Math.min(r.height/2,30),inside=y>4&&y<innerHeight-4,t=inside?document.elementFromPoint(x,y):null;
return{x,y,h:innerHeight,inside,disabled:!!e.disabled,cover:t&&t!==e&&!e.contains(t)&&!t.contains(e)?(t.className||t.tagName)+'':''}"""


def sh(*a, **k):
    return subprocess.run(a, capture_output=True, text=True, **k)


class visit:
    def __init__(self, url, width=None, keep_tab=False):
        p = urlparse(url)
        if p.scheme not in ("http", "https") or p.hostname not in ("localhost", "127.0.0.1", "::1"):
            raise SystemExit(f"webuser only drives a site on this Mac, not {url}")
        self.url, self.base, self.width, self.keep = url, f"{p.scheme}://{p.netloc}/", width, keep_tab
        self.bounds = None

    def __enter__(self):
        self.bounds = sh("osascript", "-e", 'tell application "Safari" to get bounds of front window').stdout.strip()
        sh("open", "-a", "Safari", self.url)
        try:
            time.sleep(1.5)
            if not self.bounds:  # Safari had no window: remember the one just made
                self.bounds = sh("osascript", "-e", 'tell application "Safari" to get bounds of front window').stdout.strip()
            if self.width:
                l, t, _, b = map(int, self.bounds.split(","))
                self._bounds(f"{l}, {t}, {l + self.width}, {b}")
            for _ in range(20):
                if self.js("document.readyState") == "complete":
                    break
                time.sleep(.3)
            else:
                raise SystemExit("the page did not load in the front tab")
            time.sleep(.7)
            self.js("(()=>{window.__e=[];addEventListener('error',e=>__e.push(e.message));addEventListener('unhandledrejection',e=>__e.push('promise '+e.reason));const c=console.error;console.error=(...a)=>{__e.push('console '+a.join(' ').slice(0,160));c(...a)}})()")
        except BaseException:
            self.__exit__()
            raise
        return self

    def __exit__(self, *_):
        sh(N, "action", "left_click", "--state", "up")
        sh(N, "idle")
        if not self.keep:
            sh("osascript", "-e", f'tell application "Safari" to if URL of current tab of front window starts with "{self.base}" then close current tab of front window')
        if self.width and self.bounds:
            self._bounds(self.bounds)

    def _bounds(self, b):
        sh("osascript", "-e", f'tell application "Safari" to set bounds of front window to {{{b}}}')
        time.sleep(.4)

    def js(self, code):
        """Evaluates one expression in the page and returns it as a Python value. Use it to read, never to act."""
        r = sh("osascript", "-e", "on run a", "-e", 'tell application "Safari"', "-e", "set t to current tab of front window",
               "-e", f'if URL of t does not start with "{self.base}" then error "another tab is in front"',
               "-e", "return do JavaScript (item 1 of a) in t", "-e", "end tell", "-e", "end run", f"JSON.stringify({code})")
        if r.returncode:
            raise SystemExit("STOP " + r.stderr.strip()[-160:])
        out = r.stdout.strip()
        return json.loads(out) if out and out != "missing value" else None

    def _front(self):
        if "Safari" not in sh(N, "query", "app").stdout:
            raise SystemExit("STOP Safari is not in front")

    def _window(self):
        w = sh(N, "query", "window").stdout
        x, y = map(int, re.search(r"Position: (-?\d+),(-?\d+)", w).groups())
        return (x, y, *map(int, re.search(r"Size: (\d+)x(\d+)", w).groups()))

    def _click(self, d):
        self._front()
        x, y, _, h = self._window()  # the page fills the bottom of the window; screenY in Safari does not tell where
        top = y + h - self.js("innerHeight")
        sh(N, "run", "--stop-on-error", f"action move_mouse --x {round(d['x'] + x)} --y {round(d['y'] + top)}", "action sleep 0.15", "action left_click")

    def scroll(self, way="down", page=False):
        self._front()
        x, y, w, h = self._window()
        sh(N, "run", f"action move_mouse --x {x + w // 2} --y {y + h * 2 // 3}", f"action {'page' if page else 'scroll'}_{way}")
        time.sleep(.35)

    def _reach(self, name, spot):
        """Scrolls until the element is on screen and nothing (such as a sticky header) covers it."""
        d = None
        for _ in range(25):
            d = spot()
            if not d:
                print(f"  ! not on the page: {name}")
                return None
            if d["inside"] and not d["cover"]:
                return d
            before = self.js("scrollY")
            down = d["y"] > d["h"] / 2
            self.scroll("down" if down else "up", page=abs(d["y"] - d["h"] / 2) > d["h"])
            if self.js("scrollY") == before:
                break
        print(f"  ! cannot reach {name}: " + (f"covered by '{d['cover']}'" if d["cover"] else "off screen"))
        return None

    def tap(self, label, k=0, wait=1.0):
        """Clicks the k-th control whose visible name is, or starts with, the label. Returns True if a click was sent."""
        d = self._reach(repr(label), lambda: self.js(FIND % (json.dumps(label.lower()), k, SPOT)))
        if not d:
            return False
        if d["disabled"]:
            print(f"  ! disabled, not clicked: {label!r}")
            return False
        self._click(d)
        time.sleep(wait)
        print(f"  click {label!r}")
        return True

    def field(self, selector, text, k=0):
        """Clicks a field, replaces what is in it by pasting, and returns True if the field now holds the text."""
        pick = f"document.querySelectorAll({json.dumps(selector)})[{k}]"
        d = self._reach(selector, lambda: self.js(f"(()=>{{const e={pick};if(!e)return null;{SPOT}}})()"))
        if not d:
            return False
        self._click(d)
        time.sleep(.3)
        if not self.js(f"document.activeElement==={pick}"):
            print(f"  ! did not take focus: {selector}")
            return False
        old = sh("pbpaste").stdout
        sh("pbcopy", input=text)
        self._front()
        sh(N, "action", "feed", "Cmd+a")
        sh(N, "action", "feed", "Cmd+v")
        time.sleep(.4)
        sh("pbcopy", input=old)
        ok = self.js(f"{pick}.value") == text
        print(f"  {'typed' if ok else '! field does not hold the text'}: {text[:60]!r}")
        return ok

    def text(self, selector="body", n=1500):
        return self.js(f"(document.querySelector({json.dumps(selector)})||document.body).innerText.replace(/\\n+/g,' | ').slice(0,{n})")

    def controls(self):
        return self.js("[...document.querySelectorAll('a,button,input,textarea,select,summary')].filter(e=>e.getBoundingClientRect().height>0).map(e=>(e.disabled?'(off) ':'')+(e.getAttribute('aria-label')||e.innerText||e.placeholder||e.name||e.type||'').trim().replace(/\\s+/g,' ').slice(0,50))")

    def state(self):
        """Errors since the page loaded (null after a reload), alerts, sideways overflow, scroll position and size."""
        return self.js("{errors:window.__e||null,alerts:[...document.querySelectorAll('[role=alert]')].map(e=>e.innerText),overflow:document.documentElement.scrollWidth-innerWidth,scrollY:Math.round(scrollY),width:innerWidth,url:location.href}")

    def shot(self, path):
        x, y, w, h = self._window()
        sh("screencapture", "-x", f"-R{x},{y},{w},{h}", path)
