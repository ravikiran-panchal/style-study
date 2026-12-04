---
description: Install or update the style-study kit and its tools (about 700 MB once) on this computer
---

Set up style-study on this computer.

1. Run doctor as in step A of the style-study skill (`${CLAUDE_PLUGIN_ROOT}/skills/style-study/SKILL.md`). If it already says READY and the kit's version matches `${CLAUDE_PLUGIN_ROOT}/engine/ss_common.py`, say so and stop.
2. Otherwise tell the person, in one line, that this downloads about 700 MB once into `~/style-study` (Windows: `%USERPROFILE%\style-study`), and wait for their yes.
3. Run the installer, in the background if you can:
   - macOS: `bash "${CLAUDE_PLUGIN_ROOT}/setup/install.sh"`
   - Windows: `powershell -NoProfile -ExecutionPolicy Bypass -File "${CLAUDE_PLUGIN_ROOT}\setup\install.ps1"`
4. Report the doctor result and the kit folder's full path. Tell them how to start: "style-study of <links>, Figma board" (or Canva).
