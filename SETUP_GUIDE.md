# AutoClippingBot - Quick Setup Guide

This guide will walk you through setting up the AutoClippingBot from scratch on a Debian/Ubuntu LXC container.

## Prerequisites Checklist

Before starting, ensure you have:
- [ ] Root or sudo access to your LXC container
- [ ] Active internet connection
- [ ] A Telegram account
- [ ] A Google/YouTube account
- [ ] Your intro video file ready

## Step-by-Step Setup

### Step 1: System Preparation (5 minutes)

```bash
# 1.1 Update system
sudo apt update && sudo apt upgrade -y

# 1.2 Install Python and essential tools
sudo apt install -y python3 python3-pip python3-venv git wget curl

# 1.3 Verify Python installation
python3 --version  # Should be 3.8 or higher
```

### Step 2: Install yt-dlp (2 minutes)

```bash
# 2.1 Download latest yt-dlp
sudo wget https://github.com/yt-dlp/yt-dlp/releases/latest/download/yt-dlp -O /usr/local/bin/yt-dlp

# 2.2 Make it executable
sudo chmod a+rx /usr/local/bin/yt-dlp

# 2.3 Verify installation
yt-dlp --version
```

### Step 3: Install FFmpeg (2 minutes)

```bash
# 3.1 Install FFmpeg
sudo apt install -y ffmpeg

# 3.2 Verify installation
ffmpeg -version
```

### Step 4: Setup Project (3 minutes)

```bash
# 4.1 Navigate to your preferred directory
cd /opt  # or ~/projects or wherever you prefer

# 4.2 Clone the project
git clone <your-repo-url> AutoClippingBot
cd AutoClippingBot

# 4.3 Create and activate virtual environment
python3 -m venv venv
source venv/bin/activate

# 4.4 Install Python dependencies
pip install --upgrade pip
pip install -r requirements.txt
```

### Step 5: Create Telegram Bot (5 minutes)

#### 5.1 Create the Bot

1. Open Telegram and search for **@BotFather**
2. Start a chat and send: `/newbot`
3. Follow the prompts:
   - **Bot name**: AutoClippingBot (or any name you like)
   - **Username**: Must end in 'bot' (e.g., `my_autoclipping_bot`)
4. **Copy the bot token** - it looks like: `1234567890:ABCdefGHIjklMNOpqrsTUVwxyz`

#### 5.2 Get Your Chat ID

1. Send any message to your newly created bot
2. Open this URL in your browser (replace `<YOUR_BOT_TOKEN>`):
   ```
   https://api.telegram.org/bot<YOUR_BOT_TOKEN>/getUpdates
   ```
3. Look for the `"chat":{"id":123456789}` section
4. **Copy the chat ID number**

Example response:
```json
{
  "ok": true,
  "result": [{
    "message": {
      "chat": {
        "id": 123456789,  ← This is your chat ID
        "first_name": "Your Name",
        "type": "private"
      }
    }
  }]
}
```

### Step 6: Configure YouTube API (10 minutes)

#### 6.1 Create Google Cloud Project

1. Go to: [Google Cloud Console](https://console.cloud.google.com/)
2. Sign in with your Google account
3. Click **"Select a project"** → **"New Project"**
4. Enter project name: `AutoClippingBot`
5. Click **"Create"**

#### 6.2 Enable YouTube Data API v3

1. In the left menu, go to: **"APIs & Services"** → **"Library"**
2. Search for: `YouTube Data API v3`
3. Click on it, then click **"Enable"**
4. Wait for confirmation (usually instant)

#### 6.3 Create OAuth 2.0 Credentials

1. Go to: **"APIs & Services"** → **"Credentials"**
2. Click **"Create Credentials"** → **"OAuth client ID"**
3. If prompted to configure consent screen:
   - Click **"Configure Consent Screen"**
   - Select **"External"** → **"Create"**
   - Fill in required fields:
     - App name: `AutoClippingBot`
     - User support email: Your email
     - Developer contact: Your email
   - Click **"Save and Continue"** through all steps
   - Back to Credentials page

4. Click **"Create Credentials"** → **"OAuth client ID"** again
5. Application type: **"Desktop app"**
6. Name: `AutoClippingBot Desktop Client`
7. Click **"Create"**

#### 6.4 Download Credentials

1. You'll see your newly created OAuth client ID
2. Click the **download icon** (download symbol) on the right
3. This downloads a JSON file named something like `client_secret_XXXXX.json`
4. **Rename it to**: `client_secrets.json`
5. **Move it** to your project root directory:
   ```bash
   mv ~/Downloads/client_secret_*.json /opt/AutoClippingBot/client_secrets.json
   ```

### Step 7: Configure Environment (5 minutes)

```bash
# 7.1 Copy example environment file
cd /opt/AutoClippingBot
cp .env.example .env

# 7.2 Edit configuration
nano .env
```

#### 7.3 Update these values in `.env`:

```bash
# Replace with YOUR bot token from Step 5.1
TELEGRAM_BOT_TOKEN=1234567890:ABCdefGHIjklMNOpqrsTUVwxyz

# Replace with YOUR chat ID from Step 5.2
TELEGRAM_CHAT_ID=123456789

# YouTube settings (defaults are fine, but you can change)
YOUTUBE_DEFAULT_PRIVACY=private      # Options: private, public, unlisted
YOUTUBE_DEFAULT_CATEGORY=20          # 20 = Gaming

# Optional: Adjust cleanup settings
CLEANUP_INTERVAL=24  # Clean temp files every 24 hours
CLEANUP_MAX_AGE=72   # Keep files for 72 hours before deleting
```

Save and exit (Ctrl+X, then Y, then Enter).

### Step 8: Prepare Intro Video (10 minutes)

#### 8.1 Check Your Intro Video Format

Your intro video needs to match Twitch VOD specs:
- **Resolution**: 1920x1080 (1080p)
- **Framerate**: 30fps or 60fps
- **Video Codec**: H.264 (AVC)
- **Audio Codec**: AAC
- **Audio Sample Rate**: 48000 Hz

#### 8.2 Check Current Format

```bash
ffprobe -i /path/to/your/intro.mp4
```

Look for:
- `Video: h264` ✅
- `1920x1080` ✅
- `30 fps` or `60 fps` ✅
- `Audio: aac` ✅
- `48000 Hz` ✅

#### 8.3 Convert if Necessary

If your intro doesn't match these specs, convert it:

```bash
# For 30fps intro
ffmpeg -i /path/to/your/intro.mp4 \
  -c:v libx264 -preset fast -crf 22 \
  -c:a aac -b:a 192k -ar 48000 \
  -r 30 -s 1920x1080 \
  /opt/AutoClippingBot/data/intro.mp4

# For 60fps intro (if your Twitch streams are 60fps)
ffmpeg -i /path/to/your/intro.mp4 \
  -c:v libx264 -preset fast -crf 22 \
  -c:a aac -b:a 192k -ar 48000 \
  -r 60 -s 1920x1080 \
  /opt/AutoClippingBot/data/intro.mp4
```

#### 8.4 Copy Intro to Project

If your intro is already in the correct format:

```bash
cp /path/to/your/intro.mp4 /opt/AutoClippingBot/data/intro.mp4
```

#### 8.5 Verify Intro File

```bash
ls -lh /opt/AutoClippingBot/data/intro.mp4
ffprobe /opt/AutoClippingBot/data/intro.mp4
```

### Step 9: First Run & YouTube Authentication (5 minutes)

```bash
# 9.1 Navigate to project directory
cd /opt/AutoClippingBot

# 9.2 Activate virtual environment
source venv/bin/activate

# 9.3 Run the bot for the first time
python3 main.py
```

#### 9.4 Complete OAuth Flow

1. A browser window will automatically open
2. If not, copy the URL shown in the terminal and paste in your browser
3. **Select your Google/YouTube account**
4. You'll see a warning: "Google hasn't verified this app"
   - Click **"Advanced"**
   - Click **"Go to AutoClippingBot (unsafe)"**
   - This is normal for apps in development mode
5. Grant the requested permissions:
   - ✅ Upload videos
   - Click **"Continue"**
6. You'll see: "The authentication flow has completed"
7. Return to the terminal

#### 9.5 Verify Authentication

Check that `token.json` was created:
```bash
ls -la | grep token.json
```

You should see output like:
```
-rw------- 1 user user 1234 Mar 28 10:00 token.json
```

#### 9.6 Test the Bot

1. Open Telegram on your phone or desktop
2. Find your bot (search for the username you created)
3. Send: `/start`
4. You should get a welcome message!
5. Send: `/status`
6. Everything should show ✅

### Step 10: Test Full Workflow (10 minutes)

#### 10.1 Find a Public Twitch VOD

Go to any Twitch channel and find a VOD:
- Example: `https://www.twitch.tv/videos/1234567890`

#### 10.2 Send Test Clip Command

In Telegram, send:
```
/clip https://www.twitch.tv/videos/1234567890 00:01:00-00:02:00 "Test Clip"
```

This will:
- Download 1 minute of video (from 1:00 to 2:00)
- Add your intro
- Upload to YouTube as "Test Clip"

#### 10.3 Monitor Progress

The bot will send status updates:
1. ✅ Request received
2. 📥 Downloading segment...
3. 🎬 Processing video...
4. 📤 Uploading to YouTube...
5. ✅ Upload complete! [YouTube link]

#### 10.4 Verify Upload

1. Click the YouTube link from the bot
2. Video should be visible (might be "Processing" for a moment)
3. Check that:
   - Intro plays first ✅
   - Then your clip ✅
   - Title is correct ✅
   - Privacy is set correctly ✅

### Step 11: Setup as System Service (5 minutes)

To run the bot 24/7:

```bash
# 11.1 Create service file
sudo nano /etc/systemd/system/autoclipping-bot.service
```

#### 11.2 Paste Configuration

**IMPORTANT**: Update the paths below to match your setup!

```ini
[Unit]
Description=AutoClippingBot - Twitch to YouTube automation
After=network.target

[Service]
Type=simple
User=your-username
WorkingDirectory=/opt/AutoClippingBot
Environment="PATH=/opt/AutoClippingBot/venv/bin"
ExecStart=/opt/AutoClippingBot/venv/bin/python3 /opt/AutoClippingBot/main.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

**Replace**:
- `your-username` → Your Linux username (run `whoami` to check)
- `/opt/AutoClippingBot` → Actual path to your project

Save and exit (Ctrl+X, Y, Enter).

#### 11.3 Enable and Start Service

```bash
# Reload systemd to recognize new service
sudo systemctl daemon-reload

# Enable service to start on boot
sudo systemctl enable autoclipping-bot

# Start the service now
sudo systemctl start autoclipping-bot

# Check status
sudo systemctl status autoclipping-bot
```

You should see:
```
● autoclipping-bot.service - AutoClippingBot
   Loaded: loaded (/etc/systemd/system/autoclipping-bot.service; enabled)
   Active: active (running) since ...
```

#### 11.4 View Live Logs

```bash
# View logs in real-time
sudo journalctl -u autoclipping-bot -f

# Or view the bot's own log files
tail -f /opt/AutoClippingBot/logs/bot_$(date +%Y%m%d).log
```

Press Ctrl+C to stop viewing logs.

### Step 12: Final Verification ✅

Run through this checklist:

- [ ] Bot responds to `/start` command
- [ ] Bot responds to `/status` command (all ✅)
- [ ] Test clip completed successfully
- [ ] YouTube video uploaded and playable
- [ ] Intro + clip concatenated correctly
- [ ] Service is running: `sudo systemctl status autoclipping-bot`
- [ ] Logs are being written: `ls -l logs/`

## Common Issues During Setup

### Issue 1: "yt-dlp: command not found"

```bash
# Re-install yt-dlp
sudo wget https://github.com/yt-dlp/yt-dlp/releases/latest/download/yt-dlp -O /usr/local/bin/yt-dlp
sudo chmod a+rx /usr/local/bin/yt-dlp

# Verify
which yt-dlp
yt-dlp --version
```

### Issue 2: "ffmpeg: command not found"

```bash
# Install ffmpeg
sudo apt update
sudo apt install -y ffmpeg

# Verify
which ffmpeg
ffmpeg -version
```

### Issue 3: "client_secrets.json not found"

```bash
# Check if file exists
ls -la /opt/AutoClippingBot/client_secrets.json

# If not, re-download from Google Cloud Console (Step 6.4)
# Make sure it's named exactly: client_secrets.json
```

### Issue 4: "Intro video not found"

```bash
# Check if intro exists
ls -la /opt/AutoClippingBot/data/intro.mp4

# If not, follow Step 8 again
```

### Issue 5: Bot doesn't respond to commands

1. Check bot is running:
   ```bash
   sudo systemctl status autoclipping-bot
   ```

2. Check logs for errors:
   ```bash
   tail -n 50 /opt/AutoClippingBot/logs/bot_$(date +%Y%m%d).log
   ```

3. Verify chat ID is correct:
   ```bash
   grep TELEGRAM_CHAT_ID /opt/AutoClippingBot/.env
   ```

4. Test bot token:
   ```bash
   curl https://api.telegram.org/bot<YOUR_BOT_TOKEN>/getMe
   # Should return bot info
   ```

### Issue 6: YouTube upload fails

1. Check token exists:
   ```bash
   ls -la /opt/AutoClippingBot/token.json
   ```

2. If not, re-authenticate:
   ```bash
   cd /opt/AutoClippingBot
   rm token.json  # Remove old token
   source venv/bin/activate
   python3 main.py  # Will trigger OAuth flow again
   ```

3. Check API quota in Google Cloud Console

### Issue 7: Concatenation fails (codec mismatch)

Your intro must match Twitch VOD specs. Re-encode:

```bash
ffmpeg -i /opt/AutoClippingBot/data/intro.mp4 \
  -c:v libx264 -preset fast -crf 22 \
  -c:a aac -b:a 192k -ar 48000 \
  -r 30 -s 1920x1080 \
  /opt/AutoClippingBot/data/intro_fixed.mp4

# Replace old intro
mv /opt/AutoClippingBot/data/intro_fixed.mp4 /opt/AutoClippingBot/data/intro.mp4

# Restart bot
sudo systemctl restart autoclipping-bot
```

## Service Management Commands

```bash
# Start the bot
sudo systemctl start autoclipping-bot

# Stop the bot
sudo systemctl stop autoclipping-bot

# Restart the bot
sudo systemctl restart autoclipping-bot

# Check status
sudo systemctl status autoclipping-bot

# View logs (live)
sudo journalctl -u autoclipping-bot -f

# View logs (last 100 lines)
sudo journalctl -u autoclipping-bot -n 100

# Disable service (prevent auto-start)
sudo systemctl disable autoclipping-bot

# Re-enable service
sudo systemctl enable autoclipping-bot
```

## Daily Usage

Once setup is complete, using the bot is simple:

```
# In Telegram, send:
/clip <TWITCH_URL> <START-END> <TITLE>

# Examples:
/clip https://twitch.tv/videos/123456 10:30-15:45 "Epic Play"
/clip https://twitch.tv/videos/123456 01:20:00-01:25:30 "Tournament Win"
```

The bot handles everything automatically!

## Maintenance

- **Logs**: Check periodically for errors
  ```bash
  tail -f logs/bot_$(date +%Y%m%d).log
  ```

- **Disk space**: Monitor temp directory
  ```bash
  du -sh data/temp
  ```

- **Updates**: Keep yt-dlp updated (Twitch changes frequently)
  ```bash
  sudo yt-dlp -U
  sudo systemctl restart autoclipping-bot
  ```

## Next Steps

Your bot is now fully operational! Consider:

1. **Customize**: Edit description templates in `services/youtube_uploader.py`
2. **Monitor**: Set up disk space alerts
3. **Backup**: Regularly backup `.env`, `client_secrets.json`, and `token.json`
4. **Optimize**: Adjust cleanup intervals based on your usage

## Getting Help

If you encounter issues not covered here:
1. Check the main README.md
2. Review logs for specific errors
3. Search for the error message online
4. Create an issue on the GitHub repository

---

**Setup complete! Enjoy your fully automated clipping workflow! 🎉**
