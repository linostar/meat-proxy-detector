---
name: meat-proxy-detector
description: Are you a meat proxy? Scores how much real value the human adds to their AI coding sessions (intent, context, feedback, decisions, steering, verification). Reads saved Claude Code and Codex transcripts across all projects for a date range. Runs in Claude Code, Codex, Cursor and Antigravity. Outputs an overall 0-100 meat-proxy score (100 = fully a meat proxy), 10 metric scores (higher = better input), a terminal table and an HTML report. Use when the user asks to rate/audit their prompting, asks "am I a meat proxy", or runs /meat-proxy-detector.
argument-hint: "[--quick] [--source all|claude|codex] [--days N | --since YYYY-MM-DD --until YYYY-MM-DD] [--project substr] [--sample N]"
---

# Are you a meat proxy?

A "meat proxy" is a human who only relays: pastes tasks and errors, types "continue", accepts every default, and adds no judgment. This skill measures the opposite: how much the human steers.

Default scope: all projects, all supported agents, last 7 days. Pass the user's arguments through to `extract`.

**Supported history:** Claude Code (`${CLAUDE_CONFIG_DIR:-~/.claude}/projects`) and Codex (`${CODEX_HOME:-~/.codex}/sessions`). Cursor and Antigravity history is not readable (Cursor may encrypt it; Antigravity encrypts or uses undocumented protobuf), so this skill scores only Claude Code and Codex history, whichever agent runs it.

## Steps

1. Extract signals (script):
   ```bash
   S="<this skill's base directory>/scripts/meat_proxy_detector.py"
   OUT="$REPORTS/$(date +%Y%m%d-%H%M)"
   python3 -I $S extract --out $OUT/data.json <the user's arguments>
   ```
   `REPORTS` is `${CLAUDE_CONFIG_DIR:-$HOME/.claude}/meat-proxy-detector-reports` when you are Claude Code, and `$HOME/.meat-proxy-detector/reports` in any other agent (Codex, Cursor, Antigravity). If the agent's sandbox blocks writes there, ask the user to approve the command, or use `/tmp/meat-proxy-detector/reports` and say so.
   If the result has 0 prompts, tell the user and stop.

   **Quick mode:** if the arguments include `--quick`, skip steps 2 and 3. Run step 4 without `--judgments`. Quick mode scores only the automatic metrics, in a few seconds and with no LLM judging. Tell the user that a run without `--quick` gives the full score.

2. Read `$OUT/data.json`. Use `auto`, `flag_counts`, `steering_events`, `auq` (decision answers) and `samples`.
   Each sample has `prev_ai` (the end of the AI message before the prompt) and `text` (the human's own words; pastes are replaced by `[PASTE]`).

3. Score the judgment metrics (0-100) with the rubric below. Score only from the evidence. Give each metric a one-line `why` and up to 3 short quoted examples (prefix with the sample id). Then write `$OUT/judgments.json`:
   ```json
   {"intent_clarity": {"score": 0, "why": "", "examples": ["p12: \"fix it\""]},
    "context_contribution": {...}, "feedback_specificity": {...}, "decision_ownership": {...},
    "steering": {...}, "verification": {...}, "scope_control": {...},
    "summary": "2 sentences, plain language",
    "tips": ["3-5 specific actions, each tied to a weak metric"]}
   ```
   Do not score `own_words`, `rubber_stamp`, `repetition`: the script scores them. For `decision_ownership` and `steering`, the report averages your score with the script's score.

4. Render:
   ```bash
   python3 -I $S report --data $OUT/data.json --judgments $OUT/judgments.json --html $OUT/report.html
   ```
   The report also writes `$OUT/card.svg` (a share card with scores only, no prompt text) and adds the run to `history.jsonl` in the reports folder. It prints a `Trend:` line that compares this run with the last comparable run (same `--project`, same `--source`, same mode).

   Show the terminal table to the user (state that 100 = fully a meat proxy), then the `Agents:` line and the `Trend:` line, then the top 3 tips. Give the HTML path and offer `open $OUT/report.html`. Tell the user that the report has a **Share your score** section with a "Download PNG" button and a share text.

## Metrics

| Metric | Wt | Source | Measures |
|---|---|---|---|
| Intent clarity | 10 | LLM | Goal, scope, done-criteria stated |
| Context contribution | 12 | LLM | Facts the agent cannot find itself: business rules, constraints, preferences, history |
| Own words vs. relay | 8 | auto | Pastes come with ≥12 own words (hypothesis, what was tried) |
| Feedback specificity | 14 | LLM | Corrections name what is wrong, where, and why |
| Decision ownership | 14 | blend | Real choices with reasons; not "you decide" or always "(Recommended)" |
| Steering | 10 | blend | Interrupts and rejections followed by a new direction; early redirect of drift |
| Critical verification | 12 | LLM | Challenges claims, asks for proof, catches AI errors |
| Rubber-stamp avoidance | 6 | auto | Few content-free "ok/continue/yes" or accepted autosuggestions (10% free) |
| Loop avoidance | 6 | auto | No near-identical repeats or "still broken" without new info |
| Scope control | 8 | LLM | Splits work into steps, stops scope creep, says "not now" |

Metric scores: higher = better human input.

Overall **meat-proxy score** = 100 − weighted mean of the metrics that have a score. It answers "Are you a meat proxy?": 100 = fully a meat proxy, 0 = not at all.
Bands: 0-20 Pilot · 21-40 Co-pilot · 41-60 Passenger · 61-100 Meat proxy.

## Rubric (judgment metrics)

Anchor each score: **0** = never present · **25** = rare · **50** = present in about half of the relevant prompts · **75** = usual · **100** = consistent and high quality.

- **Relevance rule:** judge each metric only on prompts where it applies. Example: feedback specificity uses only prompts that react to AI output. A short "yes" to a yes/no question is correct, not a failure.
- **Intent clarity:** new-task prompts. High = outcome + constraints + done-check. Low = "do the thing", "fix it", a bare pasted ticket.
- **Context contribution:** High = the user adds domain facts, past decisions, preferences, or the reason why. Low = only commands.
- **Feedback specificity:** High = "row 2 shows UTC; the user wants local time". Low = "wrong", "no", "doesn't work".
- **Decision ownership:** read `auq` and prompts that answer AI questions. Picking "(Recommended)" is fine when the user shows they considered it. Custom answers and notes count up. "You decide" counts down.
- **Steering:** High = the user redirects when `prev_ai` shows drift, wrong assumptions or over-building. Low = many turns of "continue" while the AI goes off-track.
- **Verification:** High = "show the test output", "that API doesn't exist", "did you run it?". Low = accepts "done" claims with no check.
- **Scope control:** High = "only step 1", "skip X for now", explicit order. Low = "build everything", accepts unrequested extras.

## Privacy

Reports stay local in `${CLAUDE_CONFIG_DIR:-~/.claude}/meat-proxy-detector-reports/`. They contain prompt fragments. Do not publish or upload them unless the user asks.
