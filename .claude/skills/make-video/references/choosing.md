# Which style for which job

Each name is a folder in this client's `.claude/skills/`. Start from what the reference shows, then what the footage is.

## A person talking to camera, short and vertical

- Business or teaching reel with animations, split screen, notifications, documents: `business-short-form-reels`
- Personal or story reel, fast, with the person's own B-roll: `personal-short-form-reels`
- B-roll edit with clean captions and a few big stacked lines: `broll-stacked-text-edit`
- Speaker in a rounded panel at the bottom, animations above, plain: `explainer-panel-reel`
- The same panel with richer graphics, glass cards, real examples: `glass-explainer-reel`
- Face on top, animation on the bottom, the whole way: `split-reel` (needs a video that is already cut)
- Speaker full frame the whole way, screens floating behind the head: `depth-ui-reel`
- Speaker cut out over full-screen pictures that change: `cutout-backdrop-reel`
- Speaker cut out in the middle of four pictures: `cutout-grid-reel`
- Speaker in the lower half, pictures and memes popping above: `image-cluster-reel`
- Speaker cut out on black, the real evidence shown above: `visual-essay-reel`
- Ranking or tier list: `ranking-format`
- Captions only, one big word with small words fitted round it: `fitted-stacked-captions`
- One quick look on a short clip (glitch, polaroid, paper cut, magazine and so on): `effects`

## A long recording

- YouTube lesson, VSL or tutorial, 16:9: `educational-youtube-editor`
- Lesson recorded with a document on screen: `split-screen-document-plus-animations`
- Best moments from a YouTube video: `youtube-clips`
- Best moments from a call, podcast or interview: `coaching-call-clips`

## No footage, or mostly made from scratch

- SaaS explainer, product launch, promo, animated ad, charts, music video, kinetic type: `hyperframes`, starting with the
  file for its type in `hyperframes/references/types/`, plus `hyperframes-animation` for the motion.
- Rebuild a reference video shot for shot (only when the client owns it): `reverse-any-video`
- An episode in a known explainer format: `style-sampling`
- Maths or diagram animation: `video-use/skills/manim-video`

## Everything else

- Plain cut of any footage with no style named: `video-use`, or a `hyperframes` project with the cut on the timeline
- Music, sound effects, icons, logos, voiceover, colour grade: `media-use`
- Search or index a client's own B-roll: `personal-broll-library`
- Posts and emails from a video: `video-to-written-content`
- Watch a link and answer questions about it: `watch`

## When the reference is between two styles

Take the one whose LAYOUT matches. Layout is built into the engine and is hard to change; captions, colours, pace and
fonts are easy. Write down what you changed in `MATCH.md`.
When nothing fits, build it directly in `hyperframes` from the numbers in `MATCH.md`.

## On Windows (Ubuntu window)

Everything works the same except `split-screen-document-plus-animations`: it cannot see when the speaker looks up, so
choose the full-screen moments by hand. Fonts must be files in `brand/assets/fonts` (no Adobe Fonts).
