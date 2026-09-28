# Development workflow
## MVP Checklist
- Browse music
- Play/Pause
- Resume podcasts from saved-state
- Volume Control
- E-ink Screen
- Startup & Shutdown animations
- PCM5102 audio
- Auto-boot into WinkMan
- Graceful shutdown
- Enclosure
	- 3-D printed wheel for EC11
	- button covers
	- chassis
- UPS & 4-hour battery test 

## Getting Started
### 1 From the pi's terminal:
```bash
sudo apt update
sudo apt install -y git python3-venv python3-pip mpd
mkdir -p /home/wink/player
```
The Waveshare Python driver and system-level GPIO/SPI configuration are hardware-specific.

### 2 Pull the git project, 
Install sources from `requirements.txt`.

### 3 Setup Hardware
tbd
