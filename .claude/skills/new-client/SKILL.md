---
name: new-client
description: Set up a new client or a new type of video in the studio, or change its brand later. A short interview that saves the brand, fonts, style, references and rules once, so every later video only needs raw footage, a reference and a prompt. Use when someone says "set up this client", "new client", "new video type", "add a client in Dubai", "set up SaaS explainers", "change their colours", "new logo", "redo the setup", or when the session notes say the brand is not set up yet.
---

# Set up a client (or a type of video)

Ten minutes, once. After this the whole team has it. Ask **one question per message**, offer choices where you can, and
save each answer at once. Speak plainly. If they do not know, offer a default, say what it is, and move on.

**No folder yet?** `"$STUDIO_HOME/studio" new "<Name>"` for a client, add `--video-type` for a type of video, and
`--copy-style saas-explainer` (or any name from `studio list`) to start from a style that exists. Then work in the folder it prints.

Save answers with:

```bash
"$STUDIO_HOME/studio" set <folder-name> key=value                 # brand
"$STUDIO_HOME/studio" set <folder-name> --about key=value          # about the client
```

Never ask for a password, an API key or a login.

## The questions

1. **"Do you have anything I can learn their brand from: a website, a brand guide, a logo file, or their Instagram or YouTube link?"**
   Read it yourself and fill in as much as you can. Then confirm in one message instead of asking each thing. Save:
   `creator_name` (name on screen: the person, or the company if there is no presenter), `brand_name`, `handle`, `platform`,
   `niche` (one sentence: who they help, with what), `accent` (hex code), `accent_name`, `bg` (dark background, default
   `#050505`). Show the colour before you save it. Put the logo in `brand/assets/` and a square face picture at
   `brand/assets/avatar.jpg`.
2. **Fonts.** "Do you have their font files? Drop them here. If not, I'll use Inter with Playfair Display for key words."
   Copy files to `brand/assets/fonts/`. Save `font_main_name`, `font_main_bold={"file":"X.ttf"}`, `font_main_regular`, and if they want it
   `font_accent_name`, `font_accent`, `font_caption_name`, `font_caption`. Always use a font FILE: the rest of the team
   does not have the fonts on this computer. Only fonts the client is allowed to use.
3. **Who watches** (`--about`): `audience`, `region` (Dubai, US), `language`, `spelling` (US, UK), `tone`. For a region,
   ask what matters there: language or subtitles, currency, public holidays, anything that must not be shown.
4. **What we make** (`--about`): `video_kinds`, `usual_length`, `usual_shape`, `cta` (what viewers should do at the end).
5. **The references, the most important question.** "Send me two or three videos that look the way you want theirs to look."
   For each: `"$STUDIO_HOME/studio" study "<file or link>" "videos/_references/<short-name>"`, LOOK at the pictures it makes, fill in its
   `MATCH.md`, and write what you learned into `STYLE.md`. Ask "which part do you like most?"
6. **Rules.** "What must never be in their videos? Words, claims, competitors, colours, music?" Save to `STYLE.md` under Never.
   Regulated clients (health, finance, property): ask which claims need proof or a disclaimer.
7. **Who approves**, and what a finished video must include (logo at the end, subtitles file, square version).

A **type of video** (SaaS explainer, podcast clips) has no brand of its own: ask only 4, 5 and 6, plus "which client's
brand should it use, or a neutral one?". For neutral, set `accent` to `#4C7DFF`, `creator_name` to the folder's name and
`niche` to what the videos are about.

## Finish

1. Fill in every line of `STYLE.md`. Where a real answer is missing, write "not decided yet".
2. `"$STUDIO_HOME/studio" set <folder-name> setup_done=true` then `"$STUDIO_HOME/studio" build <folder-name>`.
3. Show a still in their colours and fonts (one title line, one caption) so they can see it is theirs.
4. `"$STUDIO_HOME/studio" save "Set up <Name>"` shares it with the team. Say what was shared: brand, style and rules, never videos.
5. Tell them the one thing to do next: drop in a raw file and a reference, and say what they want.
