# For the owner of this repository

## Add or remove people

On GitHub: the repository > Settings > Collaborators > Add people. They get an email and have to accept it. Remove them in the same place.

On a personal GitHub account, everyone you invite can change everything, including the editing styles. Keep the repository private: it contains paid skills that are for the team only.

## Change something for everyone

Edit it here, then commit and push. Everyone gets it with `./studio update`.

- The standard every video meets: `guides/QUALITY.md`
- How Claude works on every video: `.claude/skills/make-video/SKILL.md`
- The final reviewer: `.claude/agents/final-check.md`
- A style for every client: `skills/<style>/`
- Tool versions: `versions.env` (test on one computer first)

`./studio save` only ever sends `clients/` and `video-types/`, so an editor cannot change these by accident.

## What is never shared

Videos, footage, music, downloads, keys and each person's own answers stay on their computer (`.gitignore`). A check before every save stops big files, media and anything that looks like a password.

Still worth a look now and then: client brand files ARE shared with the whole team. Do not put contracts, prices or logins in a client folder.

## When someone leaves

Remove them on GitHub. They keep the copy already on their computer, so ask them to delete it.
