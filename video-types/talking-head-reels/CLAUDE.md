# Talking-head reels

This folder is for one client, or one type of video. Everything made for Talking-head reels lives here.

- **Any editing request here: use the `make-video` skill.** Setting up or changing the brand: `new-client`. Feedback that
  applies next time too: `save-lesson`.
- Brand answers: `client.json`. The look: `STYLE.md`. Corrections already given once: `LESSONS.md`. Read all three before editing.
- Editing styles: `.claude/skills/<style>/SKILL.md` in THIS folder. They already carry this client's colours and fonts. If a style
  with the same name exists in `~/.claude/skills`, ignore that one and read this folder's.
- Videos go in `videos/<date-title>/`: `raw`, `reference`, `work`, `final`.
- Run the studio as `"$STUDIO_HOME/studio"` (the folder two levels up). Never edit files in `.claude/` or `.studio/`: they are remade.
- Never mix clients: nothing from another client's folder is used, shown or mentioned here.
- The person you are helping is a video editor, not a programmer. Plain words.
