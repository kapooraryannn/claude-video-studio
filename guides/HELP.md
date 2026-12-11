# When something goes wrong

First, check the computer:

```bash
./studio doctor
```

It lists what is missing and how to fix it. Or paste the problem to Claude and say "fix this".

## Common ones

- **"The studio is not installed yet"**: run `./install.sh` in `~/claude-video-studio`.
- **"Permission denied" when you run it**: `chmod +x install.sh studio`
- **Claude does not know the client**: you opened Claude somewhere else. Use `./studio open <client>`.
- **It looks like a different brand**: say "which brand are you using?". Then `./studio build <client>`.
- **A style keeps asking set-up questions**: answer them once. They are saved for that client.
- **The font is wrong**: the font file must be in the client's `brand/assets/fonts`. A font that is only on your computer will not be on your teammate's.
- **A reference link will not download**: save the video yourself and drag in the file. Instagram nearly always needs this.
- **No sound effects**: run `./install.sh --questions` and give it your folder, or leave it empty to use the ones that come with the studio.
- **"Not delivered"**: it says why. Fix that, or say "deliver it anyway because..." and your reason is written down.
- **It runs out of usage**: your Claude plan has a limit that resets. Make one video at a time, and give fewer, clearer rounds of notes.
- **"Two people changed the same client"**: say to Claude "combine my notes with the team's and save again".

## ElevenLabs (optional, for more exact cuts)

Never paste a key into Claude, into a file here, or into a message. Make a key at elevenlabs.io with Speech to Text access, then run this yourself with your key in place of the dots, and open a new window.

Mac:

```bash
echo 'export ELEVENLABS_API_KEY="..."' >> ~/.zshrc
```

Windows (Ubuntu window):

```bash
echo 'export ELEVENLABS_API_KEY="..."' >> ~/.bashrc
```

## Windows

- **Type in the Ubuntu window, not PowerShell.**
- **Put raw files where Ubuntu can reach them fast.** Type `explorer.exe ~/claude-video-studio` to open the folder, and copy them into the client's `videos` folder.
- **It is slow or stops halfway:** Ubuntu gets half of the PC's memory. Close other programs. 16 GB is the sensible minimum.
- **Adobe Fonts do not work there.** Use font files.
- **One style is limited:** the document-beside-speaker style cannot tell when the speaker looks up, so tell it which moments to show full screen.
