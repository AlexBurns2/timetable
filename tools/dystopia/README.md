# Dystopia: the Home poster prototype

Art for a planned theme that is not built yet. Nothing here is used by the site, and `tools/` is not deployed. The scripts
make the Home poster from one photo: a cheek plate is rendered into it, then the result is printed as a poster. A second,
dark poster is an X-ray of the same crop.

The photo, the radiograph and the fonts are not in the repo (see PHOTO-LOG.md, "Dystopia"). Keep each download in its own
folder outside the repo. Run every script with `python -I` (or Blender with `--factory-startup`), from somewhere other than a
download folder, and pass the files as arguments: they are data.

Needs numpy, opencv-python, Pillow and segno, and Blender 4.2 for the renders. The owner's own running Blender and its
add-on are never used: each render is a separate background Blender.

## The scripts

- `layout.py`: shared by the others, numpy only. It holds the camera match (a 100 mm lens, about 30 px a millimetre at the
  eye), the face proxy's depth, the traced fingers, and the hardware's shape: the cheek plate's outline, the seam along the
  nose, the split along the cheekbone, the facets, bolts, the points where the fingertips lift the plate, and the
  mechanism. `machine_h` gives the hardware's height off the skin at any pixel.
- `details.py`: the plate's fine surface (scratches, hex sockets, an engraved part code) as a 16-bit bump map.
  `python -I tools/dystopia/details.py <out>/detail.png`
- `face.py`: the Blender renders, at the photo's framing.
  `"C:/Program Files/Blender Foundation/Blender 4.2/blender.exe" -b --factory-startup -P tools/dystopia/face.py -- <mode> <out folder> <detail.png> [samples] [size %]`
  - `hw`: the plate, bolts and mechanism over a shadow-catching face proxy (`hw_rgba.exr`, `hw_shadow.exr`);
  - `clay`: the bare proxy in the same light, so the compositor can tell where the photo is in shadow;
  - `xray`, `xray-eye`, `xray-hand`: X-ray solids on a white ground. For the film, render `xray` with `DY_NOPANEL=1 DY_MU=0.35`
    (xray.py works out the plates itself) and `xray-eye` with `DY_MU=0.1`, at 50 %.
- `comp.py`: puts the render into the photo. This is the raw composite, before any print treatment. The photo's
  fingers stay in front. The skin's edge lies over the plate, with a thin lip, a gap and its shadow. Fine cracks run out
  into the skin where the fingertips press. The metal takes the photo's own light, warmth, softness and grain.
  `python -I tools/dystopia/comp.py <photo.jpeg> <render folder> <out folder>` writes `home-light-raw.png` and `masks.npz`.
- `xray.py`: the radiograph. Bone comes from the Wellcome film, with its orbit set behind the photo's eye. The plates'
  density comes from their thickness. The bolts, screws, actuator, finger bones and (in the second film only) the hidden
  lens eye come from the renders.
  `python -I tools/dystopia/xray.py <photo.jpeg> <wellcome.jpg> <render folder> <masks.npz> <out folder>`
- `poster.py`: the sheets.
  - `light` makes the two-ink sheet (a black dot screen, finer round the seam and the fingers, and a cyan line screen for
    the machine, slightly out of register), the one-ink sheet (navy on grey bone, folded and worn), a side-by-side of the two,
    the 1920-wide band and 100 % crops.
  - `dark` makes the film sheets, with and without the eye, and their bands.

  The QR code only ever points to the site's home page.

  `python -I tools/dystopia/poster.py light <home-light-raw.png> <masks.npz> <fonts folder> <out folder>`

  `python -I tools/dystopia/poster.py dark <home-dark-film.png> <home-dark-film-eye.png> <fonts folder> <out folder>`

## Order

details, then face `hw` and `clay` (100 %), then comp, then poster `light`. For the dark poster: face `xray`, `xray-eye`
and `xray-hand` (50 %), then xray, then poster `dark`.

## Round 3: seams in the photo's own skin

A blind audit failed round 2's metal plate: it read as a sticker. Round 3 makes a much smaller edit instead. The photo's
cheek stays the surface, and hairline panel seams are cut into it.

- `gapmetal.py`: the only rendered parts, in a separate background Blender. `strip` is the steel bed that shows where a
  seam opens a few px wider; `rivet` is one small domed rivet. Both are lit by one large soft light up and to the left, in a
  dark room, and rendered at twice the size they are used at.
  `"C:/Program Files/Blender Foundation/Blender 4.2/blender.exe" -b --factory-startup -P tools/dystopia/gapmetal.py -- <strip|rivet> <out.png>`
- `seams.py`: cuts four seams. They run where the lower lid meets the cheek, along the side of the nose, under the
  cheekbone (above the index fingertip, which stays on real skin) and down towards the nasolabial line. Each seam is where
  a plane meets the face proxy in `layout.py`, so it curves with the cheek.
  - Each seam has a dark groove about 3 px wide, with a 1 px lit lip on the edge that turns to the light. A few px of soft
    occlusion fall on the other side. All of it comes from the exact distance to the seam, so it is never stair-stepped.
  - Two stretches open wider and show the steel. There are three rivets, and contact shadow where a seam runs under a
    finger.
  - Each panel's skin is moved a pixel or two, so the pores break at the seam. It is also softened a little and given a
    faint sheen where the key light already falls.
  - Everything added is blurred to the cheek's focus and given the photo's own grain, measured per brightness band.

  `python -I tools/dystopia/seams.py <photo.jpeg> <folder with strip.png and rivet.png> <out folder>` writes
  `home-light-raw3.png` and a difference against the source (`home-diff3-x8.png`, `home-diffmask3.png`).
- `poster.py light ... --one-screen --suffix 3` prints the merged picture in one dot screen and one ink. The second ink
  stays in the furniture only, so the print no longer sets the edit apart.
  `python -I tools/dystopia/poster.py light <home-light-raw3.png> - <fonts folder> <out folder> --one-screen --suffix 3`

## Round 4: the socket side, on the low-angle photo

This round uses a new photo (Unsplash, black and white, logged in PHOTO-LOG.md) and the owner's own design. It makes the
raw composite only; the red duotone print is done elsewhere.

- `layout4.py` holds the geometry, in the photo's own pixels:
  - the 2.4 : 1 band;
  - the light, worked out from the catchlights;
  - the socket and its rim;
  - the brow line, the steel under it, and `offset_line()`, the same mitred offset the Blender sweep uses;
  - the panels, as straight runs with angled corners, each with a tone offset and whether it is still filmed;
  - the screws, the tag and the hair edge.

  It is plain Python, so Blender can import it too.
- `parts4.py` renders every solid part in a separate, headless Blender. The camera is orthographic, 1 Blender unit is
  100 px, and parts are rendered at twice their size. The light is a soft window above the camera, a little to the left,
  built into the world, so it has no hard edge. Exposure is -2, which `comp4.py` undoes, so highlights keep headroom.
  - `socket`: a turned-metal rim (the same width all the way round) and a bore going into the head. Inside are laced cable
    forms in rows: bundles of wires tied with lacing cord, with a knot at each turn. Single wires break out to rows of
    terminal pins, some wearing banded sleeves (bands, not numbers, since the design has no text). It also writes
    `socket-depth.png`, so the composite can darken the inside with depth.
  - `brow`: the sharp bevel and the bare steel face, swept along the brow line. The face is crowned like a brow ridge.
  - `tag`: an aluminium tag printed with a date grid (no words), with three cells punched and four rivets.
  - `film`: the clear film on the newest panels, with one corner turned up and curling, and a pull tab. A clear sheet only
    shows by what it does to the panel under it, so this mode renders three passes over a stand-in plane: `-w`, `-b` and
    `-bare`.
  - `screw`: one hex-socket screw head.

  `"C:/Program Files/Blender Foundation/Blender 4.2/blender.exe" -b --factory-startup -P tools/dystopia/parts4.py -- <socket|brow|tag|film|screw> <out.png> [samples]`
- `comp4.py` builds the composite:
  - It fills in the eye, its lids and lashes, the brow and stray brow hairs under the housing. The fill is smooth, and the
    forehead's own unevenness is added back as a field with the same spectrum.
  - Panels are the photo's own pixels, lifted or lowered a few levels. The housing dips towards the socket and is shaded
    by that form.
  - Gaps are 18 px wide, wider at corners, and black inside. Edges that face the light get a 1-2 px lit lip; edges that
    face away get a soft roll-off.
  - Screws are set into the surface. Then the socket, the brow steel and the tag go on with contact shadows cast away from
    the light.
  - For the film, its reflection is added and what it lets through is multiplied in.
  - Her hair is put back on top by unmixing it from the skin behind it, so strands cross the tag and the steel.
  - Last, the synthetic parts are blurred to the photo's focus and given grain with the forehead's spectrum, as strong as
    the photo's at each brightness.

  `python -I tools/dystopia/comp4.py <photo.jpg> <render folder> <out folder>` writes `home-raw4.png` (the band at full
  size), a 1920-wide band, 100% crops beside the source, a 25% side-by-side, and a difference mask.

## Round 5: built in 3D on her face

The socket side again, but modelled in 3D on a head fitted to the photo and rendered through the photo's own camera.
The head is the base mesh logged in PHOTO-LOG.md; `head5.py` appends it (by name, from a `--factory-startup` Blender
with auto-run off) into a plain `.npz`.

- `layout5.py`: the photo's measurements (landmarks, outline, the traced lines round the eyes and nose, the brow, the
  socket's opening) and the camera, which `fit5.py` writes into `camera5.py`.
- `fit5.py`: the head fit. A pose with the head's proportions free by 12 % at most, a small smooth correction (4 mm), and
  then a larger local one (8 mm, faded out 20-40 mm away) where the hardware goes only.
  `python -I tools/dystopia/fit5.py <head.npz> <fit folder>`
- `views5.py` and `scene5.py clay`, then `fitcheck5.py`: the check pictures, `fitcheck-local.png` among them (her lines
  against the fitted head's, with the distances).
  `python -I tools/dystopia/fitcheck5.py <photo.jpg> <fit folder> <out folder>`
- `parts5.py`: the machine parts, built in their own frames: the camera head (main lens with focus ring, iris and coated
  front element; a second camera; a depth sensor's window; one small lamp), the gimbal (yoke, tilt and pan gearmotors,
  pan gear, base), the port ring, struts, rim and hatches (skin shell over a ribbed moulding, hinge, captive screw).
- `module5.py`: renders them on their own. `beauty` is a three-quarter view on grey; `camera` is the photo's camera with
  the module posed in the socket, lit by the window the catchlights show.
  `"C:/Program Files/Blender Foundation/Blender 4.2/blender.exe" -b --factory-startup --disable-autoexec -P tools/dystopia/module5.py -- <beauty|camera> <out.png> [samples] [face5.npz]`
- `modulecheck5.py`: the camera view on grey and over the faded photo, with the socket's opening.
  `python -I tools/dystopia/modulecheck5.py <photo.jpg> <camera render> <out.png>`
- `scene5.py`: everything on the fitted head, through the photo's camera, over the band
  (`... -P tools/dystopia/scene5.py -- <mode> <face5.npz> <render folder> [samples] [albedo.exr]`):
  - `aux` and `s0`: the bare head's position and normal, and the bare head lit as the photo is;
  - `seams`: the closed panels' seams as sections of her face, in photo pixels (`seams5.json`);
  - `s1` (with `albedo.exr`): the opening cut from her face with its dark lip and gasket, the cavity going back to black,
    four hatches cut from her face (skin shell over a ribbed moulding, strap hinges on the opening's edge; one ajar, one
    wide, one folded back, one taken off), the struts under their cuts, the camera on its gimbal aimed at the viewer, the
    brow steel, the film with its peeled corner and pull tab; then the film's reflection, a mask and a depth pass;
  - `preview` and `wb`: the socket alone, quickly, for checking.
- `comp5.py`: `prep` works out the exposure and writes `albedo.exr` (the photo over s0, the eye filled in) for the
  hatches' skin; `final` makes the composite and the out5 set, `home-raw5-page-1360.png` (the page's size) among them.
  `python -I tools/dystopia/comp5.py prep <photo.jpg> <render folder>`, then
  `python -I tools/dystopia/comp5.py final <photo.jpg> <render folder> <out folder> [round 4's tag.png]`
