```text
  ██████  ██   ██  ██████  ███████ ████████       ██  ██  ██
 ██       ██   ██ ██    ██ ██         ██          ███████ ███
 ██   ███ ███████ ██    ██ ███████    ██    ████  ██   ██  ██
 ██    ██ ██   ██ ██    ██      ██    ██           ██  ██  ██
  ██████  ██   ██  ██████  ███████    ██            ██ ██  ██
  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

### AI-Powered Autonomous Desktop Assistant

> Your voice. Your command. Your assistant.

Developed by Jatin Verma.

Ghost-141 is a Python-based AI assistant designed to simplify
everyday computer tasks through voice and natural-language commands.

## Development Status

This is an active development preview, not a production-ready release.

## Features

- Professional PySide6 desktop interface
- Groq-powered AI conversation
- Whisper speech recognition
- English and Hindi voice support
- Individual user profiles
- PIN authentication
- Windows Credential Manager integration
- Optional face recognition
- Persistent personal memory
- Application and system controls
- Intelligent YouTube playback
- Web search and file operations

## Technology Stack

| Component | Technology |
|---|---|
| Language | Python |
| Desktop interface | PySide6 |
| AI inference | Groq |
| Speech recognition | Whisper |
| Text-to-speech | Edge-TTS |
| Credential storage | Windows Credential Manager |
| Platform | Windows |

## Requirements

- Windows 10 or Windows 11
- Python 3.12
- Internet connection
- Your own Groq API key
- Microphone for voice commands
- Webcam for optional face recognition

## Installation

Open PowerShell and execute:

    git clone https://github.com/JatinVerma29/Ghost-141.git
    cd Ghost-141
    python -m venv .venv
    .venv/Scripts/python.exe -m pip install -r requirements.txt

## Launch

    .venv/Scripts/python.exe launch_desktop.py

Follow the first-run instructions to configure your profile
and personal API credentials.

## Privacy and Security

- Each user configures their own credentials.
- Personal profiles are stored locally.
- Credentials are managed through Windows Credential Manager.
- Personal memory and biometric data must not be committed.
- Developer diagnostics are not exposed in the normal interface.
- Online AI and speech services may process user input.
- Microphone capture may initialize after login.
- Face recognition does not currently provide liveness detection.
- Authentication is not a substitute for Windows account security.

## Known Limitations

- Voice recognition accuracy may vary.
- AI response formatting requires further improvement.
- File operation verification is under development.
- Microphone and camera permission controls are under development.
- Fresh-install compatibility requires further testing.

## Development Roadmap

- Improved conversation formatting
- Multiline message editor
- Microphone permission and mute controls
- Speaker mute and stop controls
- Graphical face verification
- Conversation export
- Verified action execution
- Standalone Windows installer

## Developer

Jatin Verma

GitHub: https://github.com/JatinVerma29

## Copyright

Copyright 2026 Jatin Verma.

See COPYRIGHT.txt for additional information.
