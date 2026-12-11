---
name: effects
description: 14 one-command effect styles for a talking-head clip - glass-widgets, documentary, orbit, split, spotlight, checklist, timeline, phone-mockup, paper-cut, zoom-through, magazine, polaroid, glitch, kinetic-type - each rendered with HyperFrames as a short 9:16 clip in the creator's own brand. Use when the creator says "/effects <style>", "effects", "add the glitch effect", "make all the effects", "show me every effect on this clip", or asks for one of the named looks on a short stretch of a talking-head video.
---

# Effects

Engine: `scripts/fx.py` in this skill's folder (read its header). One HyperFrames project per style in `~/videos/fx-<style>`
(override with `$FX_WORK_DIR`).

Run `creator-setup` first: the name, handle, accent colour, background, off-white and fonts all come from
`~/.claude/creator-profile/profile.json`. Without a profile the effects still render, with placeholder name and colours.

## What it needs

1. **A tight 9:16 cut** of the clip (`cam_full.mp4`, 1080x1920). Use the cut step of `business-short-form-reels` or
   `personal-short-form-reels`, or scale and crop the raw clip with ffmpeg if it is already clean.
2. **A word-timed transcript** of that cut: `python3 ~/.claude/skills/creator-setup/scripts/stt.py cam_full.mp4 words.json`.
3. **The cut-out** (`cam_fg.webm`, alpha) for the styles marked "yes" below:
   `npx hyperframes remove-background cam_full.mp4 -o cam_fg.webm` (or a green-screen key if they filmed on green).

```bash
python3 ~/.claude/skills/effects/scripts/fx.py <style|all|a,b,c> --cam cam_full.mp4 --fg cam_fg.webm \
  --words words.json --t0 <start s> --dur 4 --out <folder or file.mp4> --audio cam_full.mp4
```

Optional: `--images <folder>` (pictures for orbit; default the profile's reel covers, else stills from the clip),
`--day 07` (the number on the DAY tile, zoom-through title and magazine issue), `--issue "MAY 2026"`,
`--eyes 33` (eye height in % of the frame, for zoom-through).

| Style | Look | Needs the cut-out |
|---|---|---|
| glass-widgets | dark glass cards round the speaker: counter + bars, render progress, 4K ring, DAY tile, "Edited by Claude" pill | no |
| documentary | letterbox bars, graded down, accent wash, title, name lower third with handle, Follow tap | yes |
| orbit | pictures circling at chest height, back half passing behind the speaker | yes |
| split | off-white top half with a bar chart, speaker in the bottom half | no |
| spotlight | room dimmed, accent dot-matrix reveal, neon "Claude" behind the speaker | yes |
| checklist | dot-matrix tint clearing while "Claude is editing your clip" ticks 5 steps | no |
| timeline | clip in a rounded window, editor tracks below, captions landing on the track, playhead + timecode | no |
| phone-mockup | the clip playing in a floating, tilting phone on an accent glow, Reels UI with the handle | no |
| paper-cut | speaker with a white sticker outline over torn coloured paper, stop-motion jitter, "CUT IT OUT" label | yes |
| zoom-through | slow push, then a fast zoom into the eyes, flash, out into a black-and-white version with "DAY 01" | no |
| magazine | off-white bordered cover: name masthead, coverlines, issue number, barcode | yes |
| polaroid | camera flashes freeze two moments into polaroids that drop onto the frame | no |
| glitch | RGB split and slice jumps on the words, scanlines, blinking REC tag | no |
| kinetic-type | each word slams in huge above the head, one at a time, room dimmed in the accent colour | yes |

## Rules

- Pick a 4 s stretch where the speaker talks with their hands and their face is clear; nothing important at the edges.
- The on-screen text (titles, coverlines, chart labels) is example copy: change it in `scripts/fx.py` to fit the
  creator's topic when they ask, and keep it short.
- Never reuse another creator's footage or graphics; every look is built from scratch.
- Check one still per style (`ffmpeg -ss 2 -i out.mp4 -frames:v 1 still.jpg`) before delivering.
- The fonts in `assets/fonts` (Inter, Cormorant Garamond; SIL Open Font License) are the defaults when the profile has no fonts.
