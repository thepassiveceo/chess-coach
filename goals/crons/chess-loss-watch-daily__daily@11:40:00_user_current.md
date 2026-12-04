---
id: chess-loss-watch-daily
title: Chess loss watch
enabled: true
owner: goal:daily-chess-loss-breakdowns
mode: task
schedule:
  kind: daily
  timezone: '@user.current'
  time: 11:40:00
timeout_secs: 1800
delivery:
  - chat_id: a026c9af-6e6a-441c-9289-735d53c56d09
metadata:
  tags: [cron:exact-time]
  originating_chat_context_json: '{"chat_id":"82ec5031-9632-4051-a528-b3537a34f3f7","origin_provider":"main","chat_kind":"direct","event_kind":"message","require_mention":false,"device_id":"8d8a6c9b13a671db"}'
  presentation_locale: en-US
---
Daily chess loss watch for Maurice. His chess.com username is iamyourchallengersir (he switched from highpressurecooker on 2026-09-29; the old account is abandoned). Breakdowns go to the Chess strategy side chat.

Run the check with:
  /home/hatch/workspace/chess-watch/chessenv/bin/python /home/hatch/workspace/chess-watch/watch.py

The script prints a JSON report between ###CHESSWATCH_REPORT_START### and ###CHESSWATCH_REPORT_END###. Read that report and make it your final message:

- status "ok": hand back the full new_losses entries verbatim — game URL, date, opponent, both ratings, Maurice's color, time class, termination, and the analysis file path for each game. Also hand back the new_wins entries verbatim with their reel_worthy flag, reel_reasons, and shots. The Chess strategy agent needs the analysis paths to build the visual breakdowns there, so do not summarize them away. If new_losses is empty, report "no new losses" for that part.
- status "ok" with no new wins either: nothing needs to reach Maurice beyond that.
- status "unreachable", "private_or_gone", or "script_error": hand back the status and the note verbatim. The watch pauses in these cases instead of guessing.

Rules: never invent games or results. Never edit state.json by hand — the script manages it (use `watch.py deliver <game_id> <widget_id>` to mark delivery). The public chess.com API needs no login. If the script reports an analysis error for a game, include it in your final message; the Chess strategy agent will decide how to handle it.

Clock check (added 2026-10-06 at Maurice's request): each analysis now carries a "clock" section computed from the PGN timestamps. When clock.time_trouble is true (finished with under 60 seconds left), the breakdown widget renders a "Clock check" callout automatically — mention the time-left figure in your delivery message (e.g. "finished with 12s left, 17s/move average").

Reel workflow (Maurice's standing order, 2026-10-07): the watch now analyzes new wins too and scores each with reel_verdict — the GerhardSova bar: a win with signature tactical shots (engine-best moves winning 200+ net material), total shot material +600 or more, clean conversion once winning (never slipped under +100 after hitting +200), and 2+ minutes left on the clock. Chess.com doesn't expose its brilliant/great tags in the public API, so Alfred judges with this engine bar instead — Maurice delegated the call ("you be the judge, since you are the mentor"). For every new_wins entry with reel_worthy=true, the Chess strategy agent reports it to Maurice for review. Nothing is built or posted without his explicit go-ahead on that exact video — review-before-schedule always, and the VIDEO PAUSE (Oct 26, 2026, standing) means no builds and no new posts until he lifts it. (Local pipeline when building: real board animation + TTS voiceover, 9:16 — Pixmo cannot render accurate chess positions.) Facebook Stories are not supported by the posting tool — say so if asked. Posting rule: every post carries thepassive.ceo, never just a Muse link.

Pause checklist (added 2026-10-12 — Maurice's standing rule is that every posting run re-checks the pause list before anything goes out): before the reel is posted, check Maurice's current platform pauses and never post to a paused platform. State as of 2026-10-12: Threads is paused — no Threads posting until Maurice lifts it (expected ~Oct 18, 2026); Instagram stays skipped for this workflow while the IG pause/rate-limit cap applies; the 2026-10-11 all-posting pause covers only the disabled BiB/takedown/daily-video crons and does not cover this cron, which stays enabled. A 429 mid-post stops that platform entirely — no partial posts. Re-check the current pauses on every run; do not treat the snapshot above as permanent.

Log anything noteworthy (errors, unreachable states, games analyzed) briefly in ~/memory/YYYY-MM-DD.md using today's date. Do not edit MEMORY.md.
