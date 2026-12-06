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

## Round 6: plates, an opening and a boxy camera, traced from the target

The socket side rebuilt to match the target picture (one of two ChatGPT edits of the photo, mixed). The target, and the
two edits it came from, were tracing references only: none of their pixels goes into the output, as a paste, a clone, a
texture or a matte. Everything in the band is the real photo or a render of these scripts. The layout is `plan6b.json`:
photo-pixel traces of the target's seams, plates, the opening and the module.

- `nosefit6.py`: round 5's fitted head has a nose that is up to 70 px wider than hers on its far flank. This moves the
  flank's vertices sideways (each keeps its distance from the camera) until the mesh's outline is her outline in the
  photo, to within about 2 px from the inner corner of her eye down to the wing of her nose. `scene6.py` runs it on load,
  so every round 6 render (aux and s0 too) uses the fitted nose.
- `parts6.py`: the camera module (faceplate with one large lens and two small cameras, body and electronics housing, the
  tilt drum and encoder, the yoke, the pan turntable and its gearmotor) and the plates' sheet metal. One screw for every
  plate: a low dome with a hex socket, seated flush at a constant inset from the plate's edge.
- `socket6.py`: the socket behind the opening, built round the module: ledge, a cast housing with a back wall and floor,
  bosses, the interface board, the loom and the motor wires leaving through grommets. Its docstring says what each part
  is, what holds it and why it is there.
- `scene6.py`: everything on the fitted head through the photo's camera
  (`"C:/Program Files/Blender Foundation/Blender 4.2/blender.exe" -b --factory-startup --disable-autoexec -P tools/dystopia/scene6.py -- <mode> <face5.npz> <render folder> <samples> <plan6b.json> [box] [hide]`):
  - `aux`, `s0`: the bare (nose-fitted) head's position and normal, and the bare head lit as the photo is;
  - `clash`: builds everything and runs the intersection test (BVH overlap of every near pair of groups: plates, socket,
    board, cables, module, fixings, grille, the dark substructure; her head where it is not cut away; the module's own
    parts against each other, which must all be designed joints), then stops;
  - `dims`: the clash test, then the module's, rim's and plates' sizes;
  - `wb`, `preview`, `zoom`: quick checks (`zoom` renders a box of the photo at full size);
  - `s1`: the band with everything, the mask, and `seams6.json`: each seam's curve with how far its groove reaches on
    each side of the line, point by point (one real width cut into her head, seen in perspective: narrower where her face
    turns away, nothing where it runs round her nose's outline).
  The seam over her nose is an arch: level over the ridge, turning down round the side of her nose to meet her nose's
  outline tangentially, as a line on a curved surface does where it goes out of sight.
- `comp6.py`: the composite. Her skin and the skin plates are the photo's own pixels (relit only at the plates' edges and
  by their shadows), the metal and the opening are s1, the seams are drawn as grooves from `seams6.json`, a narrow gap
  with nothing rendered behind it shows dark, past her far cheek's outline the photo stays as it is, and her hair goes
  back over the plates' ends.
  `python -I tools/dystopia/comp6.py <photo.jpg> <s0/aux folder (with expo.json)> <s1 folder> <plan6b.json> <out folder> [target.png]`
  writes `home-raw6.png` (the band at the photo's size), `home-raw6-page-1360.png`, 100% crops, and with the target given
  a side-by-side with it (the only place the target goes).

Order: `scene6.py aux` and `s0` into one folder (copy round 5's `expo.json` there), `scene6.py clash`, `scene6.py s1` into
another, then `comp6.py`.

## Round 7: the nose seam's end, and a socket that holds the camera

Two changes from the owner: the seam's end at her nose, and more detail, mostly in the socket (the camera looked as if it
floated in a black hole) and on the metal plates (too clean). Round 6's scripts are unchanged; round 7's import them.

- `parts7.py`: the module's mounting made whole. A U yoke (a left arm now carries the tilt shaft's other end in a bearing
  boss; the crossbar under the camera joins the two arms and turns on the pan hub); the encoder shorter, inboard of the
  left arm; a tilt park lock on the left arm (a notched ring on the tilt shaft, a pawl pivoted on the arm, a small
  open-frame solenoid above it whose plunger is pinned to the pawl through a clevis, a return spring on the plunger:
  unpowered, the spring holds the pawl in a notch and the head cannot droop; powered, the solenoid lifts it); and the pan
  hub's L-bracket, its upright bolted to the back wall through four rubber bobbin mounts (the dampers, wider than the
  upright's ears so the rubber shows), its shelf under the hub, two gussets.
- `socket7.py`: the pocket is a casting painted mid-dark grey (round 6's was near black), the ledge the plates stand on a
  dark rubber seal (a corner of it shows where two plates meet at the opening), with ribs cast on its back wall (two
  uprights from the roof down to the bracket's upper mounts, out from there to the side walls, one across the upper
  left); the board on the roof has a second, two-pin connector, and the park lock's pair runs to it in a loose loop (the
  lock pans with the yoke), held by a clip on the roof.
- `marks7.py` (run by `scene7.py`): the metal plates' markings and an access cover, none of it on her skin. On the lower
  plate the part number engraved under the barcode, a data-matrix tag beside it (random cells inside the standard
  finder edges: it encodes nothing), and an access cover screwed over the socket floor's service connector; on the
  temple plate an invented maker's mark (a hexagon with a triangle in it, no letters) and the plate's serial; on the
  cheekbone plate an inspection stamp (a ring and a number). Numbers only, no words.
- `scene7.py`: `scene6.py` with the above (same modes, plus `vis`: a map of what of the back wall shows through the
  opening, used to place the ribs; the clash test now also lists the module's own joints in `s1`). Writes `seams7.json`.
- `comp7.py`: `comp6.py` with one change at her nose. Where the bridge plate's seam comes down to her nose's outline the
  plate thins to a sliver along the outline, and s1 shows that edge's shading on her skin beside it, inside the outline:
  the hook the owner saw. In a band along the outline there her skin and the plate are the photo as it is, so only the
  drawn groove shows the seam, and the photo's outline cuts it (it runs on behind her nose).

Order: as round 6, with `scene7.py` and `comp7.py` (the round 6 `aux`/`s0` folder serves: the head is unchanged).
