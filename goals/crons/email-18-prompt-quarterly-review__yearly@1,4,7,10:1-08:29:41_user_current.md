---
id: email-18-prompt-quarterly-review
title: Email 18 chess prompt — quarterly review
enabled: true
owner: goal:chess-puzzle-factory
mode: task
schedule:
  kind: yearly
  timezone: '@user.current'
  time: 08:29:41
  dom: [1]
  month: [1, 4, 7, 10]
timeout_secs: 7200
delivery:
  - chat_id: 82ec5031-9632-4051-a528-b3537a34f3f7
metadata:
  tags: [cron:timing-window:3600s]
  originating_chat_context_json: '{"chat_id":"82ec5031-9632-4051-a528-b3537a34f3f7","origin_provider":"main","chat_kind":"direct","event_kind":"message","require_mention":false,"device_id":"8d8a6c9b13a671db"}'
  presentation_locale: en-US
---
Quarterly review of the Email 18 chess puzzle factory prompt — keep the prompt matching the real setup, the way the Nov 21, 2026 update did.

Each run:
1. Read the current prompt source at ~/workspace/workflow-library/professional-prompts/chess-puzzle-factory-prompt.md, then read the live pipeline: ~/workspace/chess-watch/puzzle-factory/puzzle_factory.py, ~/workspace/chess-watch/puzzle-factory/doctor.py, the lessons in ~/AGENTS.md, and the recent entries in the Alfred's Log side-chat memory (~/side-chats/82ec5031-9632-4051-a528-b3537a34f3f7/MEMORY.md). Note anything about the setup that changed since the last prompt update: engine/model versions and settings (Stockfish version, Threads, Hash, depths), thresholds (150cp factory, 100cp / Masters-drop doctor), Ollama handling (model, install path, restart-before-briefs, retries), run practices (detached nohup runs, incremental behavior), and new gotchas.
2. Compare the prompt against that setup. Find material differences the prompt does not reflect.
3. If there are material changes, update the prompt: edit the source, rebuild the prompt library with ~/workspace/whiteboard/build_prompts_library.py, verify the rebuilt page carries the changes and the prompt count matches the live page, deploy, verify the Email 18 card live on https://thepassive.ceo/prompts/, then swap the group file in the Muse Prompt Builders Facebook group (Files tab "Upload file" button — never the group-home composer — download the new file back, verify its md5 matches the source exactly, only then delete the old file post, confirm 25 files total). Then report to Maurice in Alfred's Log what changed.
4. If nothing material changed, stay silent — log the check to the daily log at ~/memory/YYYY-MM-DD.md and send no message.

Scope limits: ONLY the Email 18 chess puzzle factory prompt. Do not touch any other prompt, the Business in a Box prompt, or Email 5 (the main chat owns Email 5). Do not change the factory scripts themselves — if the setup itself is broken or needs a code fix, report it to Maurice instead of changing code. Do not edit MEMORY.md.
