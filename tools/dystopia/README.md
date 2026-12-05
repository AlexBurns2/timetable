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
