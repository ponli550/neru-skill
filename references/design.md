# Banners and posters: Inkscape, Blender, print and Canva

Worked example: `~/Projects/Hobby/neru-canva/`, the "MISSION: KISS 2027" banner (3 x 1.5 m).

| File | Use |
|---|---|
| `print_banner.py` | plans the shapes, styles the flat version, turns Montserrat text into outlines |
| `print_draw.py` | neru draws every shape in Inkscape and measures the error |
| `scene3d_valorant.py` | builds the 3D scene from neru's shapes and renders it |
| `compose_valorant.py` | puts logos and the vector footer on the render |
| `PROMPT-VALORANT.md` | the directed prompt |

```
ask → directed prompt → preview → neru draws outlines → Blender adds depth → logos and text on top → check at full size → Canva
```

## Ask first

Style or theme, real size, where it will hang, and vector logos. Look through the user's existing pages for these
before asking. The KISS brand kit already said "Valorant Theme" and every banner had logos; missing both cost two redos.

## Pick the route

neru is the optional part of this pipeline. Blender gives most of the look and Inkscape gives clean vectors, while neru
only traces shapes that code has already planned. Choose before drawing, and tell the user which route you picked.

| The user wants | Route |
|---|---|
| The best print, fastest | Code writes the SVG, Blender renders, Inkscape only exports. Skip neru |
| To watch or film it being drawn, or asked for neru to draw | neru draws in Inkscape, then Blender |
| The result in Canva | Either route, then neru pastes it in at the end |
| To adjust the 3D by hand | They need the Blender app, and the script must save a `.blend` file (it does not yet) |

- Cost of drawing with neru: 44 shapes took 70 s, were up to 1.9 mm off at 3 m wide, and tied up the mouse. SVG written
  by code is exact and leaves the mouse free.
- This suits bold, geometric, low-poly styles. Realistic people and characters are untested, so say so before promising them.
- All of this comes from one banner. Update this section when another job shows something different.

## Who does what

neru draws outlines and works the apps. Code plans, styles and composes. Blender makes depth, light and shadow.
neru never touches Blender. Say this split when reporting.

## Inkscape

- **Pen tool for anything that will be printed.** Click each node, `Return` to finish, `Escape` to deselect. 44 shapes,
  worst error 0.9 units on a 1400-unit page (1.9 mm at 3 m). Use the Ellipse tool for circles.
- **Pencil only for loose sketches.** 23 of 140 strokes were off by more than 4 px. Smoothing crushes small shapes, and
  a stroke that starts near the end of the selected path is joined to it.
- Draw in your own new file. The user may have work open, so check the main window's title before every batch.
- Calibrate: draw one known line, save, and read the SVG to get zoom and offset. Then compare the saved nodes with the plan.
- Colour: click a palette swatch for fill, `left_click --modifier shift` for stroke. Later strokes inherit it.
- A tooltip can become window 1. Read `AXMainWindow`, not `window 1`.

## Blender without the app

Cycles runs from Python with no window and no system install. The package needs a matching Python version; 3.13 worked with 5.3.1.

```sh
uv venv --python 3.13 "$DIR/bv" && uv pip install --python "$DIR/bv/bin/python" bpy shapely fonttools
"$DIR/bv/bin/python" -W ignore scene3d_valorant.py OUT.png 1800 48                      # preview: width, samples
"$DIR/bv/bin/python" -W ignore scene3d_valorant.py OUT.png 9000 48 676 805 84 226       # re-render one area only
```

- `$DIR` in a temporary folder may be cleared, which means downloading `bpy` again.
- On the M4 Pro: about 9 s at 1800 px and 175 s at 9000 px. The first run also took about a minute to warm up.
- Use shapely to build and cut flat shapes, then a filled 2D curve with extrude and bevel to make them solid.
- Keep the camera straight on and use `shift_y`. The flat layout then stays in place while tops and floor become visible.
- Set the view transform to `Standard`, or brand colours shift.
- Build tubes from one straight rod per segment with a ball at each joint. A single bent curve gets thin at corners.
- Large surfaces that should be flat colour: use emission and no specular, or shadows make them blotchy.
- To fix one letter, re-render its area and paste it in. End the patch in a gap between objects, or a seam shows.
- Save the full render in the project. Logos can then be swapped without Blender.

## Print

- Picture at 75 dpi at final size suits a large banner seen from about 2 m. Keep text and simple shapes vector.
- Add bleed (30 mm was used) and convert text to outlines.
- **Inkscape's PDF export flattens a linked SVG at low resolution.** An NUS crest came out 167 px wide. Embed a
  2400 px PNG instead.
- Check the PDF itself: `pdfimages -list` for the dpi of every image, `pdffonts` for leftover fonts, `pdfinfo` for size.
- Look at crops at full size. A broken letter was invisible in the small preview.
- Never redraw official crests by hand. Use real files, say where each came from, and flag any that are too small.
- Colours are RGB. Tell the user to ask the printer for a CMYK proof.

## Canva in Safari

- **The first click after focusing Safari is often swallowed.** Click a blank area, then the target, then check the screen.
- Look at any page by clicking its thumbnail. The page title field and add buttons sit close by, so aim at the upper half.
- **New page after the current one:** `Cmd+Return`. The "Add" buttons between thumbnails ignored clicks.
- **Insert an image:** save the clipboard text, put the file on the clipboard, paste, then restore the text:
  `osascript -e 'set the clipboard to (POSIX file "/path/banner.jpg")'`, then `Cmd+v` once Safari is confirmed in front.
- **Fill the page:** select the image, then More, then "Replace background" (scroll the menu down).
- **Better logo files:** zoom in with `Cmd+=` so Canva loads larger images, then read them from the page's `img` elements.
  Zoom back out afterwards. Do not alter the image links to ask for other sizes.
- **Confirm the save** by loading the design in a fresh tab. Another open tab can be offline and out of date.
- Add new pages and leave the existing ones alone. Edit only when the user asked for it.
- Canva's AI panel (Cora) failed in an earlier test because its layout kept moving. It was not retried.
- An inserted banner is one flat image. Say so, and send the printer the PDF rather than a Canva export.
