# Testing a local web app as a first-time user

neru is the user, code is the fixer. Kitar3D had 136 passing tests while its asset report counted `"1,200"` laptops
as 1. Typing one messy list into the real page showed it.

```
run a copy without keys → neru uses the app → read the screen → fix the copy → neru again → apply to the project
```

## Before the first click

1. Read the README and AGENTS.md. Find what costs money, sends something, or signs in.
2. Clone the project into the scratchpad and run it from there. A clone leaves out ignored files such as `.env`, so
   it has no keys. Start servers with `env -i PATH="$PATH" HOME="$HOME"`, and point paid services at
   `http://127.0.0.1:9`, where nothing answers.
3. Run the existing tests for a baseline.
4. Find the smallest screen the app supports and test at that size or wider. Below it, layout faults prove nothing.
5. Tell the user to keep hands off the mouse, and for how long.

## The script

`scripts/webuser.py` finds a control by its visible name and clicks it with the real mouse. JavaScript only reads.

```python
import sys; sys.path.insert(0, "/Users/irfanali/.claude/skills/neru/scripts")
from webuser import visit
with visit("http://127.0.0.1:5173/", width=1400) as u:
    u.tap("Check one item")
    u.field("textarea", 'jenis,kuantiti\nLaptop,"1,200"\n')
    print(u.state(), u.controls(), u.text("main"))
    u.shot("/absolute/scratchpad/path/1.png")
```

- It refuses hosts other than localhost. On exit it closes its tab, restores the window and stops neru.
- `tap` and `field` return False and print a line starting with `!` when something is missing, covered or disabled.
- `field` pastes. It puts back text that was on the clipboard, but not a copied picture or file.
- Run with `PYTHONDONTWRITEBYTECODE=1`. Keep each run under a minute, and look at the screenshots.

## What to try

- Every example the app offers. They are what a demo uses.
- Bad input: empty, `-5`, `0`, `abc`, `2.5`, `"1,200"`, an unquoted comma, an item the app does not know.
- Going on with nothing chosen. Look for a message that asks for something the screen has no control for.
- After each submit: is the result visible, or is the page still scrolled to where the form was?
- Back, start over, and a refresh halfway.
- The promises on the page. "Never guessed" is a claim to test.

## Before calling it a bug

- **Suspect the test first.** Record where a click landed before blaming a button. One "dead button" was a click
  123 px too high.
- **Prove the starting point.** A scroll test that starts at 0 passes without testing anything. Record the value
  before and after.
- **Rule out your own setup.** Missing keys and blocked services cause messages the user never sees.
- **Restart a server without watch mode** after changing its code.

## Fixing and reporting

- Fix one bug at a time in the clone, with a test, then apply the same diff to the project. Check first that the
  project has not changed. Make patches with the real git (`which -a git | grep '^/'`), because the `rtk` wrapper
  shortens diffs and the patch is then invalid.
- Leave changes uncommitted unless asked. Never include the user's own edits.
- Report three groups: fixed, real but not fixed, and not tested.
