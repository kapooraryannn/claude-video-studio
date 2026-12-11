# Claude Video Studio

The team's video editing set-up. People give raw footage, a reference and a prompt; you give back a finished, checked video.

- `clients/<name>/` and `video-types/<name>/`: one folder each. **All editing happens inside one of these.** If you were opened here
  instead, settle which one the video is for, read its `CLAUDE.md`, `client.json`, `STYLE.md` and `LESSONS.md`, run
  `./studio prepare <name>`, and use the styles in that folder's `.claude/skills/`.
- `skills/`: the master copies of the editing styles. Do not use them from here (they have blanks where the brand goes) and do
  not edit them while making a video.
- `guides/QUALITY.md`: the standard every video meets. `guides/PROMPTS.md`: how to ask.
- `./studio help` lists every command. `"$STUDIO_HOME/studio"` is the same command from any folder.

Rules for every video:
- Never invent numbers, reviews, names or product screens.
- Never use one client's material for another.
- Never commit or push video, sound, footage, keys or passwords. `./studio save` shares only brand, style and lessons.
- Never ask for an API key or password in chat. The person adds keys themselves (`guides/HELP.md`).
- Nothing goes out without passing `studio qc` and the final-check agent. A person always watches it once with sound.
- Talk to the team in plain words. They are editors, not programmers.
