# NeuroMex

NeuroMex is an AI-assisted video editing project. It contains a Python client/server workflow and a PySide6 desktop UI prototype. The companion `NeuroPR` directory contains the React/Vite frontend prototype.

## Layout

- `NeuroMex/` — Python workflow, desktop UI, prompts, and project notes.
- `NeuroPR/` — React/Vite frontend prototype.

## Secrets and local runtime files

Copy `NeuroMex/apikeys.example.json` to `NeuroMex/apikeys.json` locally and add your own Gemini API keys. The real key file and generated media/results are ignored by Git and must not be committed.

The client currently expects the local runtime tools `ffmpeg` and `ffprobe`. Python and frontend dependencies are described by the imports and `NeuroPR/neuropr/package.json`.

## NeuroPR development

```powershell
cd NeuroPR/neuropr
npm install
npm run dev
```
