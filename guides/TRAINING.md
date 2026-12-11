# Teach it a client, or a type of video

"Training" here means giving a folder a brand, good references, and lessons from feedback. Claude reads them before every edit.

## A folder for each client

```bash
./studio new "Dubai Realty"
```

Then open it with `./studio open dubai-realty` and say **"Set up this client"**. It asks about the brand, fonts, viewers, references and rules.

## A folder for each type of video

```bash
./studio new "SaaS explainers" --video-type
```

Use this when many clients want the same kind of video. Four come ready: `saas-explainer`, `talking-head-reels`, `youtube-long-form` and `podcast-clips`. Start a client from one of them with:

```bash
./studio new "Acme" --copy-style saas-explainer
```

## The five things that make it good

1. **Two or three references that look the same as each other.** Ten different ones teach it nothing.
2. **Real fonts and a logo**, as files, in `brand/assets`.
3. **A finished video the client loved.** Say "study this, it is exactly what they like".
4. **Notes after every video.** Say "always" or "never". They go into `LESSONS.md` and beat everything else.
5. **Read `STYLE.md` once a month.** Delete rules that are no longer true. It is plain text: edit it yourself.

Expect the first video to need notes, and the fourth or fifth to need almost none.

## Share it

```bash
./studio save "Added captions rule for Dubai Realty"
```

This sends brand, style and lessons to the team. Videos, footage, music and passwords are never sent. Get everyone else's with `./studio update`.

## Keep clients apart

One client's footage, results or screens never go in another client's video. Claude is told this too, but it is your job to open the right folder.
