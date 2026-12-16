# JARVIS — Personal AI Assistant ⚡

A personal AI assistant project for **Linux and Android**, inspired by the AI assistant from Iron Man.

JARVIS aims to bring together a futuristic animated plasma interface, local AI, natural voice interaction, PC automation, and PC–phone connectivity.

> **Status:** Active development. Features listed below may be planned, experimental, or incomplete.

## ✨ Project Goals

- **Plasma Interface** — An animated, reactive plasma sphere.
- **Local AI** — Integration with Qwen running locally.
- **Voice Interaction** — Speech recognition and voice responses.
- **Natural Conversations** — English, Hindi, and everyday Hinglish support.
- **Wake-Word Activation** — Hands-free activation when the PC is awake.
- **PC Automation** — Voice-based assistance with computer tasks.
- **Screen Search** — A Circle-to-Search-inspired experience for selecting screen content and searching it.
- **Android Companion** — A future phone companion connected over Wi-Fi.

## 💻 Platforms

- Linux desktop — primary development platform.
- Android — companion app planned.

## 🧠 AI & Voice Technologies

- Qwen (local language model)
- Whisper / faster-whisper (speech recognition)
- Piper (text-to-speech)
- openWakeWord (wake-word detection)
- Python

## 📁 Project Structure

The project is being developed in stages. Existing previous build components are being preserved while current J.A.R.V.I.S build is developed.

```text
JARVIS/
├── jarvis_core/
├── tools/
├── voices/
├── README.md
└── .gitignore
```

*The structure may change as development progresses.*

## 🚀 Development Roadmap

- [x] Initial plasma sphere renderer
- [x] Initial current J.A.R.V.I.S build prototype files
- [ ] Integrate the plasma interface with the current J.A.R.V.I.S build AI bridge
- [ ] Connect local Qwen AI
- [ ] Integrate voice interaction
- [ ] Add wake-word activation
- [ ] Build screen-search functionality
- [ ] Develop Android companion
- [ ] Package Linux application (`.deb`)
- [ ] Build Android APK

## 🔒 Privacy & Security

JARVIS is intended to prioritize local processing wherever practical. Some features may use external services, such as web search. Network and microphone permissions will be documented as those features are implemented.

Do not commit passwords, API keys, personal data, model weights, or private configuration files.

## 🤝 Contributions

Suggestions, bug reports, and contributions are welcome as the project develops.

## 📜 License

License to be decided.

---

**JARVIS — Your personal AI assistant, under development.** ⚡
