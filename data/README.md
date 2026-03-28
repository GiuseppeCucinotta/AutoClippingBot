# Data Directory

This directory contains:

## intro.mp4
Your pre-recorded intro video that will be added to the beginning of each clip.

**Requirements:**
- Resolution: 1920x1080 (1080p)
- Framerate: 30fps or 60fps (must match your Twitch VOD settings)
- Video Codec: H.264 (AVC)
- Audio Codec: AAC
- Audio Sample Rate: 48000 Hz

**To convert your intro video:**
```bash
# For 30fps streams
ffmpeg -i your_intro.mp4 -c:v libx264 -preset fast -crf 22 -c:a aac -b:a 192k -ar 48000 -r 30 -s 1920x1080 intro.mp4

# For 60fps streams
ffmpeg -i your_intro.mp4 -c:v libx264 -preset fast -crf 22 -c:a aac -b:a 192k -ar 48000 -r 60 -s 1920x1080 intro.mp4
```

## temp/
Temporary directory for:
- Downloaded VOD segments
- Processed videos (intro + clip)
- Intermediate files

**Note:** This directory is automatically cleaned based on the settings in `.env`:
- Files older than `CLEANUP_MAX_AGE` hours are deleted
- Cleanup runs every `CLEANUP_INTERVAL` hours
