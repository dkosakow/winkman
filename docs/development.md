# Development workflow
MVP Checklist
☑ Browse music
☑ Play/Pause
☑ Resume podcasts
☑ Volume
☑ E-ink Connection and UI tweaks
☑ Startup animation
☑ Shutdown animation
☐ PCM5102 audio
☐ Auto-boot into WinkMan
☐ Pi Zero 2 W
☐ Battery powered
☐ Enclosure
	- 3-D printed wheel for EC11
	- button covers
	- chassis
☐ 2-hour battery test (1000mAh to start. 3000mAh available but require adapter. 

## Why development runs from the PC
VS Code Remote installs a server and extension host on the Pi. On the 1 GB Raspberry Pi 3B+, that consumed enough RAM to fill swap and create sustained SD-card I/O waits. 
The result looked like failed SSH. The entire Pi was actually swap-thrashing 100s of MB and struggling (dropping ssh). 
The preferred workflow keeps VS Code and Git on Windows and uses the Pi to be deployed to via Powershell (PS) scripts. 

## One-time Pi preparation
From Windows Terminal:
```powershell
ssh wink@10.42.0.2
```
The pi is plugged in via ethernet to the PC to speed up file transfers and reduce contributions of finicky wlan. 
On the Pi:
```bash
sudo apt update
sudo apt install -y git tmux python3-venv python3-pip mpd
mkdir -p /home/wink/player
```
The Waveshare Python driver and system-level GPIO/SPI configuration remain hardware-specific and must already be installed as they are today.
Optional: remove the unused VS Code server after confirming no Remote sessions are running:
```bash
rm -rf ~/.vscode-server ~/.vscode-remote
```
This recovers disk space. It is not required for the new workflow. (though a few processes needed pkill'd since they kept running even after vscode shutdown the ssh extension)

## First deployment
Edit `scripts/deploy.ps1` only if the defaults differ:

```powershell
$Remote = "wink@10.42.0.2"
$RemotePath = "/home/wink/player"
```

From the repository root:

```powershell
.\scripts\deploy.ps1 -Bootstrap
```

`-Bootstrap` creates the virtual environment and installs `requirements.txt`. Later deployments can use:

```powershell
.\scripts\deploy.ps1
```

The deploy script sends only files committed in the current Git `HEAD`. Commit before deploying so the Pi always corresponds to a reproducible revision.

## Running with tmux

SSH to the Pi, then:

```bash
tmux new -s winkman
cd /home/wink/player
source .venv/bin/activate
python main.py
```

Detach without stopping WinkMan:

```text
Ctrl+B, then D
```

Return later:

```bash
tmux attach -t winkman
```

Useful tmux commands:

```text
Ctrl+B, C       new window
Ctrl+B, N       next window
Ctrl+B, P       previous window
Ctrl+B, "       split horizontally
Ctrl+B, %       split vertically
```

Because keyboard controls require a TTY, running inside tmux preserves them. Press `q` in WinkMan's terminal for graceful application shutdown.

## Local edit/deploy/test loop

```powershell
git status
git add .
git commit -m "Describe the change"
.\scripts\deploy.ps1
ssh wink@10.42.0.2
```

On the Pi:

```bash
tmux attach -t winkman
```

Stop the old process gracefully with `q`, then start the deployed revision:

```bash
python main.py
```

## Rollback

On Windows:

```powershell
git log --oneline
git checkout <known-good-commit>
.\scripts\deploy.ps1
```

After testing, return to your branch:

```powershell
git switch main
```
