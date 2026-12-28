# Drawing with neru, and making the drawing move

Worked examples: `~/Projects/Hobby/neru-aerial/`. `world/draw.py` is the drawing script, `world/props.html`
the page it draws on, `world/export.js` saves the ink, and `GAMEPLAY.md` holds the fight rules.

**Start from the ocean scripts for a new sketch.** They are the smallest complete example, in `art/`:

| File | Use |
|---|---|
| `pen.py` + `pen.html` | the pen on its own: give it strokes, get the recorded lines back. See `mesh.md` |
| `ocean.py` + `paper.html` | still print: plans the strokes, writes a preview SVG and the page, then draws |
| `ocean_move.py` + `ocean_move.html` | moving version: draws in checked batches, saves the ink into a standalone page |

`python3 -I ocean_move.py WORKDIR` writes the drawing page. Open it in Safari, wait 4 s, then run
`python3 -I ocean_move.py WORKDIR "$N" OUT.html` to draw and save. The strokes are planned in screen
coordinates for a page area of 756 x 840 starting at y = 125, so check the window size first.

## Who does what

neru only drags the mouse. Code plans the points, and a local page records the ink. Rotation, colour,
shading and motion belong to the page. Say this split plainly when reporting, so neru is not credited
with work the page did.

## Draw

1. **Plan** each stroke as a list of points. Render a still preview first; it costs no mouse time and catches
   layout mistakes, such as a tail running off the edge. Decide now whether it will move: lines cut around a
   shape cannot be reused once that shape moves, so draw them at full length and let the page cut them.
2. **Open** a local HTML page with a full-window canvas that records pointer events. Wait about 4 s: drawing
   before the page settles loses strokes.
3. **Find the offset** between screen and page: move the mouse to a known point and compare it with the
   `clientX/clientY` the page saw. Do not guess the toolbar height.
4. **Tell the user** to keep their hands off the mouse, and for how long. It is their pointer, there is no
   undo, and one nudge ruins a stroke.
5. **Drag** each stroke in one `run`, so nothing gets in between:

```sh
"$N" --timeout 40 run --stop-on-error \
  "action move_mouse --x 300 --y 400" "action sleep 0.03" \
  "action left_click --state down"    "action sleep 0.02" \
  "action move_mouse --x 340 --y 410" "action sleep 0.008" \
  "action move_mouse --x 380 --y 430" "action sleep 0.008" \
  "action sleep 0.02" "action left_click --state up" "action sleep 0.03"
```

6. **Work in batches of 6 strokes.** Before each batch, check that Safari is in front. After it, ask the page
   how many strokes it holds, and measure the error both ways: ink to plan, and plan to ink (`error()` in
   `pen.py`, limit 5 px). `off()` in `ocean_move.py` only does the first, so it misses cut corners. If either is wrong, roll back to the start of that batch and retry slower.
7. **Save the ink into the file**, then look at a screenshot. A correct stroke count does not mean it looks right.

| Setting | Normal | Retry |
|---|---|---|
| Longest step between points | 45 px | 25 px |
| Sleep after each move | 0.008 s | 0.015 s |

Speed seen: about 4 to 6 strokes a second (173 in 34 s, 378 in about a minute).

**Always release the button and go idle on exit**, or the user's mouse stays held down:

```sh
trap '"$N" action left_click --state up >/dev/null 2>&1; "$N" idle >/dev/null 2>&1' EXIT
```

## What went wrong before

- **Lines fused or went nearly black:** see-through ink stacks up where strokes cross. Use flat ink.
- **Small details came out rough:** zoom the page in on each part while it is drawn, then scale back.
- **A browser dark-mode extension recoloured the page's text.** Canvas is not affected, so paint text there.
- **An invisible element covered the page and ate the clicks.** Give overlays `pointer-events: none`.
- **JavaScript run through Safari returns numbers as text like `6.0`.** Parse them as floats.
- **A test caused its own errors.** Variables declared with `let` or `const` in the page may not be readable from
  injected JavaScript. Expose what a test needs on `window`, or compare the canvas pixels.
- **Fine detail vanished.** A shape made from gaps in lines cannot show anything smaller than the line spacing.
- **The wrong tab answered.** Check the tab title before running JavaScript in it.
- **Corners were cut off while every check passed.** A lost mouse event joins two good points with a straight line,
  and all the ink still lies on the plan. 15 of 222 strokes in the F1 car had this. `pen.py` now checks that every
  planned point was reached and adds points beside each corner. Still look at a close-up.
- **A crash lost all the ink.** `pen.draw` returns only at the end, so call it on about 48 strokes at a time and save
  each result, as `f1.py` does.
- **Thin lines alone did not add detail.** Zoom the page in on each stroke instead (`pen.py` does this).

## Make it look designed

Write a directed prompt first: see `directed-prompt.md` in this folder for the eight slots, a template and the
prompts that worked.

## Make it move (game dynamics)

Reuse the ink. neru has to draw again only when a new shape is needed.

- **Keep neru's lines and shift them.** Store each line as its difference from the planned one, then add the
  motion, so it still looks hand-drawn.
- **Clean loop:** every motion repeats a whole number of times in the loop. Test it by comparing the pixels just
  before and after the loop point.
- **Small reactions tell the story:** the boat lifting as the whale passes makes the whale feel huge.
- **Walking:** cut the drawing into rigid parts at the joints. Match stride length to speed, or the feet skate.
- **Every action needs a whole-body pose.** Moving only the arm looks wrong, and the user noticed at once.
  Shooting: feet wide, body side-on, both hands on the gun, recoil. Guarding: knees deeply bent, shield up.
  Striking: pull back, then step in. Legs follow the direction of travel, not the facing.
- **Each attack is wind-up, hit, recovery.** Fix the hit time and tie damage, sound and effects to it.
- **Impact is several small things together:** a freeze of 0.06 to 0.13 s, shake, shockwave, knockback, cracks,
  a damage number. Save the biggest effects for finishers.
- **Ultimate:** charge, dash, freeze, screen cut, launch. Give the defender a clear moment to block.
- **Attacks that level up with use:** make the first upgrade come early (3 uses, then 9 and 18). Each level adds
  something visible. Keep damage growth small, and keep upgrades from breaking guards or adding flashes.
- **Enemy:** it reacts late sometimes, punishes misses, and follows the same upgrade rules as the player.
- **Flashing:** keep full-screen flashes few, turn them off for `prefers-reduced-motion`, and tell the user.
- **Machines, side on:** parts that turn around the car's length (crank, gears, turbo) slide up and down in this
  view; only the wheels spin. Give moving parts their own strokes from the start, and mark anything round off-centre.

Worked example: `art/f1.py` + `f1.html`, a cutaway F1 car with moving pistons, gears and driver.

## Check it

- Preview the real page with the planned lines in place of ink, in a headless browser, before using the mouse.
- Capture a contact sheet of every pose and look at it. Error-free code hid the bad poses.
- Press the real keys with `action feed`, not only the functions behind them.
- Use simple bots for balance. Runs of 14 fights swing a lot, so compare against a baseline in the same run.
  Bots show whether it is too easy, not whether it is fun.
- Measure frame time in a busy scene.
