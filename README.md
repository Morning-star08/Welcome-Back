# Welcome Back

A small Windows welcome overlay that shows a styled greeting, local time, date, Pokhara weather, and a synced voice line.

## Setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python main.py
```

## Voice Files

The generated MP3 files are kept in `voices/` so the welcome overlay can play immediately without needing the internet. To regenerate them:

```powershell
python test_voice.py
```

## Windows Launcher

Run `start_welcome.bat` to open the overlay after a short delay. You can also add a shortcut to that file in the Windows Startup folder.

Set `WELCOME_CORNER` to choose the overlay position:

```powershell
$env:WELCOME_CORNER = "top-right"
```

Supported values are `top-left`, `top-right`, `bottom-left`, and `bottom-right`.
