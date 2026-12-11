# Claude Video Studio

Our team's video editing set-up for Claude Code. You give it raw footage, a reference video and a clear prompt. It edits, checks its own work, and hands back a finished video.

Each client, and each type of video, has its own folder with its own brand, style and lessons. Set one up once and the whole team has it.

This repository is private. Do not share it outside the team.

## What you need

- A Mac, or a Windows 11 PC. 16 GB of memory and 30 GB of free space work well.
- Your own Claude account on a paid plan that includes Claude Code. Video work uses a lot, so Max is the comfortable choice.
- A GitHub account that has been invited to this repository.
- About 20 minutes, once.

Good to have: each client's logo, fonts and music. An ElevenLabs account makes the cuts more exact (about $0.22 per hour of audio), but the free option works.

## Install on a Mac

Open the Terminal app.

1. If you do not have Homebrew, install it with the command on https://brew.sh (it asks for your Mac password).
2. Then paste these one at a time:

```bash
brew install gh
```
```bash
gh auth login
```
```bash
gh repo clone kapooraryannn/claude-video-studio ~/claude-video-studio
```
```bash
cd ~/claude-video-studio && ./install.sh
```

When `gh auth login` asks, choose GitHub.com, HTTPS, Yes, and Login with a web browser.

## Install on Windows

The tools run inside Ubuntu, a free add-on from Microsoft.

1. Right-click the Start button, choose Terminal (Admin), and paste this. Restart the PC when it finishes:

```powershell
wsl --install -d Ubuntu
```

2. Open **Ubuntu** from the Start menu. Choose a username and password when it asks (nothing shows while you type the password).
3. In the Ubuntu window, paste these one at a time:

```bash
sudo apt-get update && sudo apt-get install -y git gh curl
```
```bash
gh auth login
```
```bash
gh repo clone kapooraryannn/claude-video-studio ~/claude-video-studio
```
```bash
cd ~/claude-video-studio && ./install.sh
```

Always use the Ubuntu window for the studio. Your Windows files are under `/mnt/c/Users/<your name>/` there, and you can open the studio's folder in File Explorer by typing `explorer.exe .`

## Make a video

```bash
cd ~/claude-video-studio && ./studio
```

Pick a client. Claude opens in that client's folder. Drop in your raw file and your reference, and say what you want. The formula and examples are in [guides/PROMPTS.md](guides/PROMPTS.md).

## Learn it

- [guides/START.md](guides/START.md): your first video, step by step
- [guides/PROMPTS.md](guides/PROMPTS.md): how to ask, with prompts to copy
- [guides/TRAINING.md](guides/TRAINING.md): how to teach it a client or a new type of video
- [guides/QUALITY.md](guides/QUALITY.md): the standard every video meets
- [guides/HELP.md](guides/HELP.md): when something goes wrong
- [guides/OWNER.md](guides/OWNER.md): for the person who runs this repository
