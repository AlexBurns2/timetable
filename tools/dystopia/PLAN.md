# Dystopia Home poster: what failed, and how to make it work

Written 6 December 2026, after two prototypes (README.md, rounds 2 and 3) failed independent blind reviews.

## What the first review found (round 2, the cheek plate)

The reviewer was given the composite without being told what had been changed. They found the edit from across the room.

- **Raw composite 2/10, finished posters 2/10, X-ray: does not read as an X-ray.**
- **Sticker edge.** The plate sits *on top of* the skin with the same dark outline all round and a torn-paper shape. A real
  implant would show the opposite: skin meeting a clean machined edge, a lit lip on the side facing the light, and shadow
  in the groove.
- **Wrong tone.** A dull dark slab (about RGB 59,50,48) replaced the brightest, key-lit part of the cheek (about
  175,134,114). It doesn't carry the shape of the soft light that shows in her eye.
- **The print labelled the edit.** The skin got a dot screen and the plate a line screen (plus its own cyan ink), so the
  ink draws the edge of the edit.
- **Too clean.** The plate has about a third of the photo's grain. The seams are straight and stair-stepped, and the stamp
  is razor-sharp.
- **Flat card.** The seam runs ruler-straight across a curved cheek. The fingers cast no shadow on it, and a fingertip
  still dents it as if it were soft skin.
- **What worked:** the fingers sit cleanly in front, the rest of the photo is untouched, the bolts are a believable size,
  and the poster layout and print furniture are strong.

The references look seamless for a reason. Their "hardware" is mostly *skin-coloured*, defined by hairline seams that
follow the face, and everything shares one light, one grain and one print pass. They are generator output, so they get
that consistency for free. Our version did the opposite: a big dark slab, then a different screen on top.

## What this means

1. **Make the edit small, and let the photo carry the light.** Cut seams into the real skin rather than covering it.
   Real pixels bring their own light, grain and focus, and most of the seamlessness comes with them.
2. **Separate objects are easier than replaced surfaces.** The ear piece and the nose patch have their own outline, like
   an earring or glasses. They need a contact shadow on the skin and a few hairs over their edges, not a perfect blend
   into skin. The jaw and cheek panelling is the hard part, and seams are how to do it.
3. **Print once.** One screen and one ink pass over the finished, flattened image. Never a separate screen for the
   added parts.
4. **Grain and focus last.** Everything added gets the photo's noise (matched to its brightness) and a touch of blur to
   match the focus where it sits.

## Route 1: automatic, seams cut into the photo (tried, round 3: also failed)

Agent F redid the cheek on the same photo (`seams.py`, `gapmetal.py`, outputs in README's round 3):
- four hairline seams that follow the cheek;
- each seam a 3 px groove, a 1 px lit lip and soft shadow;
- the panel skin lightly smoothed;
- metal only in two short gaps;
- three tiny rivets;
- one print pass.

A second blind review found the sticker look gone and the light right, but the seams read as **stray hairs or threads**.
Its scores out of 10: seams 4, light 6, grain 4–5, contact 4, reads-as-hardware 2, photographed-in-camera 4. The poster
print made it worse: the 3 px lines broke into dotted wisps, and on the worn sheet they look like the fold creases.

The review's conclusion is that cutting seams into the real skin is the right idea, since reference 160 does exactly
that. What failed is the scale and the depth.

## Sizes that read (measured against reference 160)

Round 2 was too much (a slab) and round 3 too little (hairlines). This is the middle, sized to the face, not the frame:
- **Gap width** about 1/50 of the eye's width, corner to corner: 15–20 px when the eye is 1000 px wide. That's about
  five times round 3's. Widen the gap where seams meet and where they end.
- **Seam shape**: straight runs with angled corners, like moulded parts. Smooth, even-width curves read as hair.
- **Panels are separate surfaces.** Each panel is 6–12 levels (of 255) lighter or darker than the next, depending on
  which way it faces the light. The upper panel overlaps the lower: a 1–2 px lit lip, then a soft 4–8 px shadow under
  it. Keep the skin's own texture on the panels. Blurring them shows up as a smoothed patch.
- **One big dark shape** is what makes it read at a glance. Open one gap wide (50–120 px when the eye is 1000 px), with
  a black recess and real mechanism inside, where a panel lifts away from the face. Reference 160 does this near the
  fingers. On the low-angle photo it belongs at the jaw hinge under the ear.
- **Screws are set in**, not stuck on: a dark centre, a thin lit rim, a little warm light bounced from the skin, and
  the same softness as the skin around them.
- **For print**, every gap must be at least two halftone dots wide. Keep folds, creases and scratches off the face, or
  the seams read as print damage.

## Route 2: painted by hand (the owner), in Krita, Photopea or GIMP

The most dependable route, because every judgement about light is made by eye. It needs no drawing skill beyond steady
lines. All three apps are free: Krita and GIMP are installed apps, Photopea runs in the browser. Work at the photo's full
size and keep every step on its own layer.

**Before you start (one evening)**
1. Pick the photo (see "The low-angle photo" below) and open it at full size.
2. Find the light. Look at the catchlights in the eyes and the shadow under the nose and jaw. Draw an arrow on a
   scratch layer showing where the key light comes from. Every lit edge you add faces that arrow, and every shadow faces
   away from it.
3. Get the hardware photos. The cleanest source is **your own photos of real objects**. They're real photos, there's no
   licence question, and you can light them to match.
   - Put one desk lamp where the arrow says, in an otherwise dark room.
   - Shoot each object with your phone from roughly the angle the face is seen from.
   - Good objects: an old hard drive (platter, spindle, read arm), a watch case back or movement, a camera lens mount, a
     PC fan, a headphone driver, bike gears, small hinges, screws.
   - CC0 photos from Commons or Pexels also work, but matching their light is harder.

**The seams (one or two evenings)**
4. On a new layer, plan the panel lines with a thin pencil. Run them along shapes the face already has: under the
   cheekbone, down the side of the nose bridge, along the jawline, from the ear toward the corner of the mouth. Seams
   that follow anatomy read as built in. Seams that cross it read as drawn on.
5. Ink each seam in a dark, warm brown taken from the deepest shadow in the photo, not black. Set the layer to Multiply
   at about 70%. Use the widths in "Sizes that read" above: a hairline looks like a stray hair. Draw it as straight runs
   with angled corners.
6. On the side of each seam facing the light, add a 1 px highlight. Use a light skin tone on a Screen or Add layer at low
   opacity, and only where the light would catch the edge.
7. On the side away from the light, add a soft shadow 5–10 px wide (big soft brush, Multiply, about 20%). This makes the
   panel edge feel raised.
8. Panels: make each panel its own surface. Use a Curves or Levels layer masked to the panel to make it slightly
   lighter or darker than its neighbour (6–12 levels), depending on which way it faces the light. Dodge a soft sheen
   where the key light already hits. Keep the skin's texture and colour: the panels are skin-coloured plastic, and
   blurring them shows.

**The metal (one or two evenings)**
9. Exposed metal between panels: widen one or two seams into gaps. Make one of them the big dark recess where a panel
   lifts away (see "Sizes that read"). Drop a metal photo underneath, clipped or masked to the gap, and use Curves to
   bring it to the photo's darkness and warmth. It sits *in* the face, so it's darker than the skin around it, and the
   recess goes nearly black at the back.
10. The ear piece: cut out a round object, such as the drive spindle, a lens mount or a watch back. Scale it over the
    ear and match its colour with Curves. Paint a soft contact shadow under it on the skin. Paint a few strands of hair
    back over its edge with a 1 px brush in the hair's colour. Paint out any ear that shows around it with the clone
    tool.
11. The jaw: one long seam along the jawline, and a narrow metal gap under the jaw near the ear, where a hinge would be.
12. The nose patch: a small plate over the bridge, from a photographed object or a flat plate you paint. Give it a
    contact shadow, two tiny screws (a dark dot plus a 1 px highlight), and a seam where it meets the skin.

**Making it photographic (an hour)**
13. Grain: on everything you painted or pasted, add monochrome noise at 2–4%. Compare a 100% crop of real skin with your
    edit and match it.
14. Focus: blur the added parts slightly (0.5–1 px) wherever the photo itself is soft.
15. Check it:
    - Flip the image horizontally.
    - Look at it at 25% and at 100%.
    - Squint.
    - Show it to someone who hasn't seen the original and ask them where the edit starts.

    If they point at an edge, that edge needs a lip, a shadow or grain.

**Then hand it over.** Send us the flattened PNG at full size. poster.py does the print stage: one screen, one ink, the
layout, the crop marks, the seal and the QR code.

## Route 3: Blender with a matched camera

For the owner if they'd rather model than paint. This is the film-VFX way and the most work, but every shadow comes out
right.
- Match the camera with fSpy, which is free and has a Blender importer.
- Put a head model behind the photo: MakeHuman's Blender add-on, MPFB, gives a free base head. Pose and scale it until
  its outline sits exactly on the face.
- Model the panels, ear piece and nose patch on that surface.
- Light from the arrow in step 2, with a large soft area light and a dark world.
- Mark the head as a shadow catcher (Cycles: Object Properties, Visibility, Shadow Catcher). Then render the parts plus
  their shadows on the face.
- Composite over the photo, then do steps 13–15 above.

We can do the camera match and render passes, so the owner only paints the edges. That's a hybrid of Routes 2 and 3.

## Route 4: AI inpainting (not recommended)

This would match the references most easily, but it breaks the site's rule that themes use real photos, not AI art.
It's listed only so the choice is explicit.

## The X-ray (dark mode)

The review's points, for whichever route makes it:
- It needs a recognisable skull: the eye socket's rim, the cheekbone, the upper jaw and the nasal bone. Build it on the
  real radiograph (the Wellcome film, or a front-on one if we find a good CC0 or CC BY film).
- Metal on a plain X-ray is solid white, burned out. It's never translucent grey, and it has no streaks. Comet-tail
  streaks belong to CT scans, not film.
- Finger bones need joints: three bones per finger, with knuckle gaps.
- The cybernetic eye can come back here (as the owner suggested). Make it a dense white shape in the socket, with wires
  running back.

## The low-angle photo

The owner wants this framing if the technique works. The brief: a woman, head up, looking down at the camera, neutral,
almost seductive, hair tucked behind the ear. None of the shortlist (nothing downloaded) is perfect:
- **Moody portrait of a thoughtful young woman** (Pexels 29876934): best angle and gaze, camera low, eyes lowered to the
  lens. Her hands lift her hair, so the ears are mostly hidden.
- **Dramatic black and white portrait** (Pexels 34828598): best ear and jaw, short hair off the ear, strong jaw from
  below. But she looks up and away, not at the camera.
- **Low-angle portrait of brunette woman with full lips** (Pexels 18104012): the owner's own find. Pexels licence, not
  CC0. Hair covers the ear.

For Route 2, a visible ear matters less than it seems: the ear piece goes over the ear anyway. If the hair covers it, the
piece can sit under the hair's edge. A clear, well-lit jawline and the gaze matter more.
