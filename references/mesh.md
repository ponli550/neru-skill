# 3D meshes with neru

Worked example: the whale, in `~/Projects/Hobby/neru-aerial/art/`. Results are in `~/Pictures/neru-whale/`.

| File | Use |
|---|---|
| `pen.py` + `pen.html` | reusable fine pen: draws any list of strokes, zoomed in per stroke, checked and retried |
| `whale_mesh.py` + `whale_view.html` | views → closed mesh → traced mesh → viewer, STL and GLB |
| `whale_net.py` + `whale_net.html` | the same mesh turned into a picture with a directed prompt |
| `whale-ink/` | neru's recorded lines, so everything rebuilds without the mouse |

## What neru can and cannot do

neru draws lines. It cannot make faces, so code joins the points. Depth can still come from neru's own drawing:
two flat views fix the shape. Say this plainly when the user asks for "neru only".

```
side view + top view (neru) → rings and faces (code) → check it is closed → trace every edge (neru) → viewer and files
```

## Count strokes, not edges

One long stroke covers dozens of edges. Trace whole rings and whole nose-to-tail lines. The whale has 4,163 edges
and took 165 strokes in 72 s. Quads are traced; the diagonals that split them into triangles are not.

## The fine pen

A pointer moves in whole pixels, so detail comes from zoom, not from a thinner line alone. `pen.py` fits each
stroke to the window, up to 5 times larger, and stores it at true size.

```python
import pen          # run from art/, or add it to sys.path
ink = pen.draw(NERU_PATH, WORKDIR, [("#1f2fa8", .5, [(0, 0), (120, 40), (300, 10)])], zmax=5)
```

It opens its own page in Safari, reads the window position itself, and draws in batches of 6. It returns the
recorded points in the coordinates you gave. For more than about 48
strokes, call it in parts and save each result, because a crash loses the ink of that call.

## Building the mesh

1. **Views:** draw the side (back and belly) and the top (both sides, tail, fins). Read the shape back from the
   recorded lines, not from the plan, so the model really starts from the drawing.
2. **Body:** one ring per step along the length, height from the side view and width from the top view.
3. **Tail and notch:** let the rings bend backwards towards the tips. Flat rings cannot make a notch.
4. **Fins:** leave a hole in the body grid and grow the fin from its rim. Pushing a separate fin into the body
   looks the same but is not one mesh.
5. **Remove unused points** left inside the holes.

**Check before drawing**, because it costs no mouse time:
- every edge joins exactly two faces, in opposite directions
- points - edges + faces = 2, for one solid with no tunnels
- volume is positive, so the faces point outwards

Check the STL again after writing it: rounding can open gaps.

## Putting the ink back on the model

Store each recorded point as its position along the planned edge plus its small offset in the drawing's view. Add
that offset to the 3D edge. The lines then turn with the model and still look drawn.

In the viewer, sort faces by depth, fill each one, and then stroke its edges. That hides the far side without a 3D
library. For a see-through look, skip the fill and draw the far side thinner and fainter.

## Make it a picture, not a model

A clean mesh is only a model. When it is meant to be looked at, write a directed prompt first
(`directed-prompt.md`) and ask what the mesh itself could be. For the whale, the grid became a fishing net:

```
Two-colour screen print about ghost nets, the lost fishing gear that
drifts on and traps whales.
Flat warm paper with visible grain.
Hang one enormous whale below the surface, filling two thirds of the width.
One tiny red boat above it. Leave the water around them empty.
Twist: the mesh is a net. The lines that make the whale are the same
ropes that hold it.
Knots, uneven ink, red printed slightly off its outline.
Print only "NOTHING BUT NET" at the bottom.
Avoid solid shading, waves, bubbles, and any whale inside the net.
```

Thin the mesh to about every second line for this. All of them together turn into a grey texture.

## Known limits

- Two views give a smooth, rounded shape. Creases and hollows need more views or hand-set points.
- Thinned fins leave a few loose ends at the root, even with a rope drawn round it.
- Lines stretched to follow a moving point bend when the model is turned far from its starting angle.
- The whale's tail edges and fin tips are very thin. It has not been tried in a slicer or another 3D app.
- `qlmanage` hung when making an STL preview. Do not use it as a check.
