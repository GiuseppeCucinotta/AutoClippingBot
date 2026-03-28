# Project Structure

This document describes the architecture and organization of the AutoClippingBot project.

## Directory Tree

```
AutoClippingBot/
├── bot/                        # Telegram bot module
│   ├── __init__.py
│   └── telegram_bot.py         # Main bot logic and command handlers
│
├── services/                   # Core service modules
│   ├── __init__.py
│   ├── downloader.py           # Twitch VOD downloader (yt-dlp wrapper)
│   ├── video_processor.py      # Video processing (ffmpeg wrapper)
│   └── youtube_uploader.py     # YouTube upload (Google API)
│
├── utils/                      # Utility modules
│   ├── __init__.py
│   ├── logger.py               # Logging configuration
│   └── cleanup.py              # Disk space management
│
├── data/                       # Data directory
│   ├── intro.mp4               # Pre-recorded intro video (you provide this)
│   ├── temp/                   # Temporary files (auto-cleaned)
│   └── README.md               # Data directory documentation
│
├── logs/                       # Application logs
│   └── bot_YYYYMMDD.log        # Daily log files (auto-generated)
│
├── config.py                   # Central configuration module
├── main.py                     # Application entry point
├── requirements.txt            # Python dependencies
├── .env                        # Environment configuration (you create this)
├── .env.example                # Environment template
├── .gitignore                  # Git ignore rules
├── client_secrets.json         # Google OAuth credentials (you download this)
├── token.json                  # YouTube auth token (auto-generated on first run)
├── README.md                   # Main documentation
├── SETUP_GUIDE.md              # Step-by-step setup instructions
└── PROJECT_STRUCTURE.md        # This file
```

## Module Architecture

### 1. Entry Point (`main.py`)
- Application startup
- Configuration validation
- Cleanup thread initialization
- Bot lifecycle management

### 2. Configuration (`config.py`)
- Loads environment variables from `.env`
- Provides centralized configuration access
- Validates required settings
- Creates necessary directories

### 3. Bot Layer (`bot/telegram_bot.py`)
- **ClippingBot**: Main bot class
- Handles Telegram commands:
  - `/start` - Welcome message
  - `/help` - Help information
  - `/clip` - Process clip request
  - `/status` - System status check
- Coordinates service calls
- Provides user feedback
- Error handling and reporting

### 4. Service Layer

#### `services/downloader.py`
- **TwitchDownloader**: Handles VOD downloads
- Uses yt-dlp subprocess
- Implements `--download-sections` for precise clip extraction
- Time range parsing and validation
- Download verification

#### `services/video_processor.py`
- **VideoProcessor**: Handles video operations
- Uses ffmpeg concat demuxer
- Stream copy mode (no re-encoding)
- Creates concat filter files
- Adds intro to clips

#### `services/youtube_uploader.py`
- **YouTubeUploader**: Handles YouTube uploads
- OAuth 2.0 authentication flow
- Resumable upload with retry logic
- Exponential backoff on failures
- Video metadata management

### 5. Utility Layer

#### `utils/logger.py`
- Centralized logging configuration
- Console and file handlers
- Daily log rotation
- Configurable log levels

#### `utils/cleanup.py`
- Periodic file cleanup
- Age-based deletion
- Disk space monitoring
- Background cleanup thread

## Data Flow

```
User (Telegram)
    |
    | /clip command
    v
telegram_bot.py
    |
    | parse command
    v
    +------------------+
    |                  |
    v                  v
downloader.py    (validation)
    |
    | yt-dlp download
    v
extracted.mp4
    |
    v
video_processor.py
    |
    | ffmpeg concat (no re-encode)
    v
final.mp4
    |
    v
youtube_uploader.py
    |
    | Google API upload
    v
YouTube Video
    |
    | send link
    v
User (Telegram)
```

## Configuration Flow

```
.env file
    |
    v
config.py (loads & validates)
    |
    +--- TELEGRAM_BOT_TOKEN --------> telegram_bot.py
    |
    +--- YOUTUBE_CLIENT_SECRETS ----> youtube_uploader.py
    |
    +--- INTRO_VIDEO_PATH ----------> video_processor.py
    |
    +--- TEMP_DIR ------------------> all services
    |
    +--- CLEANUP_* -----------------> cleanup.py
```

## Key Design Decisions

### 1. Modular Architecture
- **Why**: Separation of concerns, easy testing, maintainable
- **How**: Each service has a single responsibility
- **Benefit**: Can replace/upgrade individual components without affecting others

### 2. No Re-encoding
- **Why**: Save CPU, preserve quality, and speed up processing
- **How**: ffmpeg concat demuxer with `-c copy`
- **Constraint**: Intro must match VOD specs exactly
- **Benefit**: 10-100x faster than re-encoding

### 3. Subprocess for External Tools
- **Why**: yt-dlp and ffmpeg are external commands
- **How**: Python `subprocess` module with proper error handling
- **Benefit**: Leverage mature, well-tested tools

### 4. OAuth 2.0 for YouTube
- **Why**: Required by YouTube API
- **How**: google-auth-oauthlib library
- **Security**: Token stored locally, auto-refresh

### 5. Automatic Cleanup
- **Why**: Limited disk space on target hardware
- **How**: Background thread with configurable intervals
- **Benefit**: Hands-off operation

### 6. Centralized Logging
- **Why**: Essential for debugging a 24/7 service
- **How**: Python logging module with file rotation
- **Benefit**: Easy troubleshooting and monitoring

### 7. Environment-based Configuration
- **Why**: Separate code from configuration, security
- **How**: python-dotenv + .env file
- **Benefit**: Easy deployment, no secrets in code

## Extension Points

### Adding New Commands

Edit `bot/telegram_bot.py`:

```python
async def cmd_newcommand(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle the /newcommand command."""
    # Your logic here
    await update.message.reply_text("Response")

# In build_application():
self.app.add_handler(CommandHandler("newcommand", self.cmd_newcommand))
```

### Adding New Video Sources

Create a new downloader in `services/`:

```python
# services/youtube_downloader.py
class YouTubeDownloader:
    def download_segment(self, url: str, time_range: str) -> Path:
        # Implementation
        pass
```

Then update `telegram_bot.py` to detect URL type and use appropriate downloader.

### Custom Video Processing

Extend `video_processor.py`:

```python
def add_watermark(self, video_path: Path, watermark_path: Path) -> Path:
    """Add watermark to video."""
    # Implementation using ffmpeg overlay filter
    pass
```

### Additional Cleanup Strategies

Extend `cleanup.py`:

```python
def cleanup_by_size(max_total_mb: int) -> int:
    """Delete oldest files until total size is under limit."""
    # Implementation
    pass
```

## Dependencies

### External Tools
- **yt-dlp**: Twitch VOD downloading
- **ffmpeg**: Video processing and concatenation

### Python Packages
- **python-telegram-bot**: Telegram Bot API wrapper
- **google-api-python-client**: YouTube Data API v3
- **google-auth-oauthlib**: OAuth 2.0 authentication
- **python-dotenv**: Environment variable management

## Security Considerations

### Secrets Management
- `.env` file (gitignored)
- `client_secrets.json` (gitignored)
- `token.json` (gitignored, auto-generated)

### Access Control
- Bot restricted to specific chat ID
- No public API endpoints
- YouTube uploads default to private

### Input Validation
- URL format validation
- Time range format validation
- Title length limits
- Command parser safety

## Performance Characteristics

### Resource Usage (Typical)
- **CPU**: 5-15% during download/upload, <1% idle
- **RAM**: 100-300 MB
- **Disk**: Temporary (depends on clip length)
  - 5 min clip ≈ 200-400 MB
  - Auto-cleaned after configurable period
- **Network**: Download + Upload bandwidth

### Processing Times (Estimates)
- **Download**: 30s - 5min (depends on clip length)
- **Concat**: 5-15s (instant, no encoding)
- **Upload**: 1-10min (depends on file size)

### Bottlenecks
1. **Network**: Download and upload speeds
2. **YouTube API quota**: ~6 uploads/day on free tier
3. **Disk I/O**: On slow HDDs

## Monitoring

### Log Locations
- **Application logs**: `logs/bot_YYYYMMDD.log`
- **System logs** (if running as service): `journalctl -u autoclipping-bot`

### Health Checks
```bash
# Check if bot is running
sudo systemctl status autoclipping-bot

# Check recent logs
tail -n 50 logs/bot_$(date +%Y%m%d).log

# Check disk usage
du -sh data/temp
```

### Key Metrics to Monitor
- Disk space in `data/temp/`
- Log file sizes in `logs/`
- YouTube API quota usage
- yt-dlp success rate

## Troubleshooting Guide

### Bot Not Responding
1. Check service: `systemctl status autoclipping-bot`
2. Check logs: `tail logs/bot_*.log`
3. Verify config: Check `.env` values

### Download Failures
1. Update yt-dlp: `sudo yt-dlp -U`
2. Test manually: `yt-dlp --download-sections "*00:01:00-00:02:00" <URL>`
3. Check VOD availability

### Upload Failures
1. Check token: `ls -la token.json`
2. Re-authenticate: `rm token.json && python3 main.py`
3. Check API quota in Google Cloud Console

### Concat Failures
1. Verify intro: `ffprobe data/intro.mp4`
2. Check codec match
3. Re-encode intro if needed

## Future Enhancements

Potential improvements (not implemented):

1. **Multi-user support**: Handle multiple chat IDs
2. **Queue system**: Process multiple clips concurrently
3. **Custom effects**: Transitions, filters, watermarks
4. **Scheduling**: Upload at specific times
5. **Analytics**: Track usage statistics
6. **Web dashboard**: Monitor status via web interface
7. **Cloud storage**: Upload to multiple platforms
8. **Playlist management**: Auto-organize uploads into playlists

---

For setup instructions, see [SETUP_GUIDE.md](SETUP_GUIDE.md)

For usage documentation, see [README.md](README.md)
