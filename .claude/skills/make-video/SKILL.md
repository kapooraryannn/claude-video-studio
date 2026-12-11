---
name: make-video
description: The studio's way to make any client video from raw footage, a reference and a prompt, through to a checked, client-ready file. Use for EVERY editing request in a client or video-type folder - "edit this", "make a reel", "make it like this reference", "SaaS explainer", "launch video", "cut this podcast", "YouTube edit", "add captions and graphics", "next video for this client" - and for changes to a video already made. It picks the editing style, matches the reference, builds, checks and packages the result.
---

# Make a video

The editor gives you three things: raw material, a reference, and a prompt. You give back one finished file that could
go to the client today. Everything between is your job. Talk to the editor in plain words, never about tools.

The standard is in `guides/QUALITY.md` (two folders up from a client folder). Read it once per session, before building.

## 1. Read the room (do this yourself, ask nothing yet)

1. You must be in a client or video-type folder (it has `client.json`). If you are not, ask which one it is for, then
   work from that folder. If `client.json` says `"setup_done": false`, offer the `new-client` skill first (5 minutes).
2. Read `client.json`, `STYLE.md`, `LESSONS.md`, and `brand/notes/*.md`. **LESSONS.md beats everything except the
   editor's message today.** Those are corrections this client already gave once.
3. Make the folder: `"$STUDIO_HOME/studio" video <client> "<short title>"`. Put the editor's files in its `raw/` and
   `reference/` (link big raw files with `ln -s`, do not copy them). Never move or change an original.
4. Look at the raw material properly: `ffprobe`, a sheet of frames, and a transcript when there is speech
   (`python3 "$CREATOR_SKILLS_DIR/business-short-form-reels/scripts/stt.py" <file> <folder>/work/words.json`).
5. Fill in `BRIEF.md`.

## 2. Study the reference

For each reference file or link:

```bash
"$STUDIO_HOME/studio" study "<file or link>" "<video folder>/reference/study"
```

Then LOOK at `opening.jpg`, `shots.jpg`, `every-second.jpg` and `cuts.jpg`, and complete `MATCH.md`. It holds the numbers
you will build to: cuts a minute, shot length, caption size and position, colours, sound. If a link will not download,
ask the editor to save the video and drop it in.

No reference given: use the reference notes in `STYLE.md`. None there either: use the closest style's default and say so.

A reference is a guide to feel, pace and structure. Never copy its wording, faces, logos, footage or music.

## 3. One round of questions, with the plan

Send ONE message. First the plan in six lines or fewer: what the video says, the opening, the look, the length and
shape, what you need that is missing, and anything in the reference this footage cannot do. Then only the questions
whose answer changes the edit (four at most, as a question card with your recommendation first).

Ask only about what you cannot find out: a claim you cannot verify, a missing logo or screen, two readings of the
prompt. Never ask what the brief, the notes or the footage already answers.

- The prompt covers everything: say the plan in three lines and start. No waiting.
- They said "just make it" or "don't ask": decide, and list what you chose at the end.

Then write `checks.json` in the video folder, so the quality check knows what right looks like:

```json
{"size": "1080x1920", "seconds": "30-60", "lufs": -14, "language": "en", "must": [], "never": [], "captions": "work/captions.srt"}
```

Leave out what does not apply (`"silent": true` for a film made to play without sound).

## 4. Pick the style

Read `references/choosing.md`, then read that style's own `SKILL.md` from **this folder's** `.claude/skills/<style>/` and
follow it. Its own folders, crops and engines are tested: use them. What wins when they disagree:

1. The editor's message today
2. `LESSONS.md`
3. `MATCH.md` (the reference)
4. `STYLE.md` and `brand/notes/`
5. The style skill's defaults

The style skill decides HOW to build. This skill decides how many times you stop: once, at step 3. Skip its own "show a
draft and wait" steps unless the editor asked for drafts, and put the finished file in the video's `work/` first.

## 5. Build

- **The words first.** Write the paper edit: the exact lines kept, in order. Hook, situation, full idea, takeaway, call to
  action. Read it as a stranger. If a line needs something said earlier, put that in. Only then cut.
- **Real things.** The client's real screens, logo, photos and numbers. Never invent a number, a review, a name or a
  screen. Something missing: a labelled placeholder, and say so.
- **Look before you render.** Snapshot every graphic, every caption line's longest case and both sides of every cut.
  Fix it in the build. Rendering is slow, so the first full render should be the right one.

## 6. Check

```bash
"$STUDIO_HOME/studio" qc "<video>" --job "<video folder>"
```

Fix every FAIL and weigh every warning. Open every picture in `work/qc/`. Then start the **final-check** agent with the
paths of the video folder and the finished video. Give it no defence of your work. Fix what it finds, render once, and run
the check again: it must pass on the exact file you deliver. After three rounds, stop and tell the editor plainly what is
still wrong.

## 7. Deliver

```bash
"$STUDIO_HOME/studio" deliver "<video folder>" --name "<Client> - <Title>"
```

Say, in this order: the file, what it is in one line, what you chose without asking, what to listen for (you can measure
sound, you cannot hear it), and anything that still needs a person. Never say it is perfect. A person watches it once, with
sound, before it goes to the client.

## 8. Changes

A change to a finished video: fix it, then check again. If the same kind of change would apply to the next video too, use
the `save-lesson` skill so nobody on the team gets told twice.
