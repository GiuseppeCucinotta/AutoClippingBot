# AutoClippingBot

Automated Twitch VOD clipping and YouTube upload bot powered by Python, Telegram, yt-dlp, and ffmpeg.

## Overview

AutoClippingBot is a Telegram bot that automates the entire workflow of:
1. Downloading specific segments from Twitch VODs using yt-dlp
2. Adding a pre-recorded intro video (optional)
3. Uploading the final video to YouTube with custom titles and metadata

Designed to run 24/7 on a resource-limited LXC container (Proxmox) with automatic cleanup to manage disk space.

## Features

- **Selective Download**: Download only the required time segments from Twitch VODs
- **No Re-encoding**: Uses ffmpeg's concat demuxer with `-c copy` for instant merging without quality loss
- **YouTube Integration**: Automatic upload with customizable titles, descriptions, privacy settings
- **Space Management**: Automatic cleanup of old files to preserve disk space
- **Concurrent Jobs**: Process multiple clips simultaneously
- **Telegram Interface**: Simple command-based interface for submitting jobs
- **Logging**: Comprehensive logging for debugging and monitoring

## Prerequisites

### System Requirements
- Linux (Debian/Ubuntu recommended for LXC)
- Python 3.8 or higher
- yt-dlp (for downloading Twitch VODs)
- ffmpeg (for video processing)

### API Credentials
- **Telegram Bot Token** (from [@BotFather](https://t.me/botfather))
- **YouTube Data API v3 credentials** (OAuth2 client secrets)

## Installation

### 1. Clone the Repository

```bash
git clone https://github.com/yourusername/AutoClippingBot.git
cd AutoClippingBot
```

### 2. Install System Dependencies

```bash
# Update system packages
sudo apt update && sudo apt upgrade -y

# Install Python 3, pip, ffmpeg, and yt-dlp
sudo apt install python3 python3-pip ffmpeg -y

# Install yt-dlp (latest version)
sudo curl -L https://github.com/yt-dlp/yt-dlp/releases/latest/download/yt-dlp -o /usr/local/bin/yt-dlp
sudo chmod a+rx /usr/local/bin/yt-dlp

# Verify installations
python3 --version
ffmpeg -version
yt-dlp --version
```

### 3. Install Python Dependencies

```bash
python3 -m pip install -r requirements.txt
```

### 4. Configure Environment Variables

Copy the example environment file and edit it:

```bash
cp .env.example .env
nano .env
```

Edit the following variables:

```env
# Telegram Bot Configuration
TELEGRAM_BOT_TOKEN=your_telegram_bot_token_here
TELEGRAM_CHAT_ID=your_chat_id_here

# YouTube API Configuration
YOUTUBE_CLIENT_SECRETS_FILE=config/client_secrets.json
YOUTUBE_DEFAULT_CATEGORY=20
YOUTUBE_DEFAULT_PRIVACY=private

# Paths Configuration
INTRO_VIDEO_PATH=data/intro.mp4
TEMP_DIR=data/temp
LOGS_DIR=logs

# Cleanup Configuration (in hours)
CLEANUP_INTERVAL=24
CLEANUP_MAX_AGE=72

# Processing Configuration
MAX_CONCURRENT_JOBS=2
```

### 5. Set Up Telegram Bot

1. Open Telegram and search for [@BotFather](https://t.me/botfather)
2. Send `/newbot` and follow the instructions
3. Copy the bot token and add it to `.env` as `TELEGRAM_BOT_TOKEN`
4. To get your chat ID:
   - Start a conversation with your bot
   - Send any message
   - Visit: `https://api.telegram.org/bot<YOUR_BOT_TOKEN>/getUpdates`
   - Find your chat ID in the JSON response
   - Add it to `.env` as `TELEGRAM_CHAT_ID`

### 6. Set Up YouTube API Credentials

#### Step 1: Create a Google Cloud Project

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project (or select an existing one)
3. Enable the **YouTube Data API v3**:
   - Navigate to "APIs & Services" > "Library"
   - Search for "YouTube Data API v3"
   - Click "Enable"

#### Step 2: Create OAuth 2.0 Credentials

1. Go to "APIs & Services" > "Credentials"
2. Click "Create Credentials" > "OAuth client ID"
3. Configure the OAuth consent screen if prompted:
   - User Type: External
   - Add your email and app info
   - Add scope: `https://www.googleapis.com/auth/youtube.upload`
4. Create OAuth client ID:
   - Application type: **Desktop app**
   - Name: AutoClippingBot
5. Download the JSON file and save it as `config/client_secrets.json`

#### Step 3: First-Time Authentication

The first time you run the bot, it will:
1. Open a browser window for OAuth2 authentication
2. Ask you to sign in with your YouTube account
3. Request permission to upload videos
4. Save credentials to `config/youtube_credentials.json` for future use

**Important**: Make sure you're running the bot with access to a display (or use SSH with X11 forwarding) for the first authentication.

### 7. Add Intro Video (Optional)

Place your intro video at `data/intro.mp4`:

```bash
cp /path/to/your/intro.mp4 data/intro.mp4
```

**Requirements**:
- Format: MP4
- Codec: Same as Twitch VODs (typically H.264 video, AAC audio)
- Resolution: Match your typical Twitch VOD resolution (e.g., 1920x1080)
- Frame rate: Match your typical Twitch frame rate (e.g., 30fps or 60fps)

If the intro is missing, the bot will skip the merge step and upload the clip directly.

## Usage

### Starting the Bot

```bash
python3 main.py
```

The bot will:
- Validate configuration
- Authenticate with YouTube (if needed)
- Start listening for Telegram commands
- Run cleanup tasks periodically in the background

### Telegram Commands

#### `/start` or `/help`
Display welcome message and usage instructions.

#### `/clip <VOD_URL> <START-END> <TITLE>`
Create a clip from a Twitch VOD and upload to YouTube.

**Example**:
```
/clip https://twitch.tv/videos/123456789 01:30:00-01:45:30 Amazing Comeback
```

**Parameters**:
- `VOD_URL`: Full Twitch VOD URL
- `START-END`: Time range in format `HH:MM:SS-HH:MM:SS` or `MM:SS-MM:SS`
- `TITLE`: YouTube video title (can be multiple words)

#### `/status`
Check bot status (active jobs, system dependencies, API connections).

#### `/disk`
Display disk usage statistics.

## Project Structure

```
AutoClippingBot/
├── config/                          # Configuration files
│   ├── config.example.yaml          # Example configuration (currently unused)
│   ├── client_secrets.json          # YouTube OAuth2 credentials (user-provided)
│   └── youtube_credentials.json     # Generated after first auth
├── data/                            # Data directory
│   ├── intro.mp4                    # Intro video (user-provided)
│   ├── downloads/                   # Downloaded Twitch clips
│   └── processed/                   # Processed videos ready for upload
├── logs/                            # Log files
│   └── bot.log                      # Main bot log
├── src/                             # Source code
│   ├── __init__.py                  # Package initialization
│   ├── bot.py                       # Telegram bot logic
│   ├── downloader.py                # yt-dlp wrapper for downloading
│   ├── video_processor.py           # ffmpeg wrapper for processing
│   ├── youtube_uploader.py          # YouTube API wrapper
│   └── utils.py                     # Utility functions (cleanup, etc.)
├── .env                             # Environment variables (user-created)
├── .env.example                     # Example environment file
├── .gitignore                       # Git ignore rules
├── main.py                          # Main entry point
├── requirements.txt                 # Python dependencies
└── README.md                        # This file
```

## Running as a Service (Systemd)

To run the bot as a systemd service that starts automatically on boot:

### 1. Create Service File

```bash
sudo nano /etc/systemd/system/autoclipping.service
```

Add the following:

```ini
[Unit]
Description=AutoClippingBot - Twitch to YouTube Clipping Bot
After=network.target

[Service]
Type=simple
User=your_username
WorkingDirectory=/path/to/AutoClippingBot
ExecStart=/usr/bin/python3 /path/to/AutoClippingBot/main.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

### 2. Enable and Start Service

```bash
sudo systemctl daemon-reload
sudo systemctl enable autoclipping.service
sudo systemctl start autoclipping.service
```

### 3. Check Status

```bash
sudo systemctl status autoclipping.service
```

### 4. View Logs

```bash
sudo journalctl -u autoclipping.service -f
```

## Workflow Details

### 1. Command Reception
User sends `/clip` command via Telegram with VOD URL, timestamp, and title.

### 2. Download
Bot uses `yt-dlp` with `--download-sections` to extract only the specified time range:
```bash
yt-dlp --download-sections *START-END -f best -o output.mp4 VOD_URL
```

### 3. Video Processing
Bot merges intro with the downloaded clip using ffmpeg's concat demuxer (no re-encoding):
```bash
ffmpeg -f concat -safe 0 -i filelist.txt -c copy output.mp4
```

### 4. YouTube Upload
Bot uploads the final video using YouTube Data API v3 with:
- Custom title (from command)
- Description template with VOD URL and timestamp
- Privacy setting (private/public/unlisted)
- Category (default: Gaming)
- Tags

### 5. Cleanup
Periodic cleanup task removes files older than `CLEANUP_MAX_AGE` hours from downloads and processed directories.

## Troubleshooting

### Bot won't start
- Check `.env` file is properly configured
- Verify `TELEGRAM_BOT_TOKEN` is valid
- Ensure `config/client_secrets.json` exists

### Download fails
- Verify yt-dlp is installed: `yt-dlp --version`
- Test URL manually: `yt-dlp --download-sections *00:00:00-00:01:00 <URL>`
- Check if VOD is still available (Twitch deletes old VODs)

### ffmpeg concat fails
- Ensure intro and clip have matching codecs/resolution/framerate
- Check ffmpeg is installed: `ffmpeg -version`
- Verify intro.mp4 exists and is a valid video file

### YouTube upload fails
- Ensure you've completed OAuth2 authentication
- Check API quota limits (default: 10,000 units/day)
- Verify video file size is under YouTube limits (128GB or 12 hours)

### Authentication browser doesn't open
- Run bot locally first to complete OAuth2 flow
- Copy `config/youtube_credentials.json` to the server
- Alternatively, use SSH with X11 forwarding: `ssh -X user@host`

## Performance Considerations

### Resource Usage
- **CPU**: Minimal (no re-encoding during concat)
- **RAM**: ~200-500 MB during operation
- **Disk I/O**: Depends on VOD bitrate and duration
- **Network**: Download = VOD bitrate × duration, Upload = final file size

### Optimization Tips
- Use SSD for temporary files (faster I/O)
- Store processed videos on HDD (larger capacity)
- Adjust `MAX_CONCURRENT_JOBS` based on CPU cores
- Set appropriate `CLEANUP_MAX_AGE` to balance disk space

## Security Best Practices

- Never commit `.env` or `config/client_secrets.json` to version control
- Set `TELEGRAM_CHAT_ID` to restrict bot to a single user
- Use `private` YouTube privacy by default
- Run bot as a non-root user
- Keep dependencies updated: `pip install --upgrade -r requirements.txt`

## License

MIT License - feel free to modify and use for your own projects.

## Contributing

Contributions are welcome! Please open an issue or submit a pull request.

## Support

For issues, questions, or feature requests, please open an issue on GitHub.

---

**Made with ❤️ for streamers and content creators**
