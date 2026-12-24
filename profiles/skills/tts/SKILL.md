---
name: tts
description: Read requested text aloud using the local gnarus-tts engine.
disable-model-invocation: true
---

Speak only the text the user explicitly requests. Never announce task completion or prompt for attention automatically.
Preserve meaning and tone, omitting Markdown formatting. Never speak sensitive information.
Pass the text to `gnarus-tts` as a single literal argument. Never interpolate it into shell code.
Report playback failures separately from task failures.
