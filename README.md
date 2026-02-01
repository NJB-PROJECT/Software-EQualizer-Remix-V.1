# CyberEQ - Advanced Music Player & Equalizer

A futuristic, Cyberpunk-themed Music Player with a 10-Band Equalizer and Spectrum Visualizer. Built with Python.

## Features
- **10-Band Graphic Equalizer**: Professional grade control (31Hz - 16kHz).
- **Spectrum Visualizer**: Real-time frequency analysis with Green-Yellow-Red gradient.
- **Cyberpunk UI**: Dark mode with Neon accents.
- **Presets**: Rock, Pop, Jazz, Classical, Bass Boost, Vocal Boost.
- **Format Support**: MP3, WAV, MP4 (Audio), OGG, FLAC.

## Requirements
- Windows 10/11 (Recommended)
- Python 3.9+
- **FFmpeg**: Required for decoding audio files (MP3/MP4).

### How to Install FFmpeg (Crucial)
1. Download FFmpeg from [ffmpeg.org](https://ffmpeg.org/download.html).
2. Extract the files.
3. Add the `bin` folder (where `ffmpeg.exe` is) to your System PATH.
   - OR simply copy `ffmpeg.exe` and `ffprobe.exe` into the same folder as this project (or the generated `.exe`).

## How to Run (Source Code)
1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
2. Run the player:
   ```bash
   python src/main.py
   ```

## How to Build (Create .exe)
1. Double-click `build_exe.bat`.
2. Wait for the process to finish.
3. The executable will be in the `dist` folder.

## Troubleshooting
- **"File not found" or Audio not playing**: Ensure FFmpeg is correctly installed.
- **Visualizer is flat**: Check if the song is playing.
