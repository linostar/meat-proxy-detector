# Privacy policy

Meat Proxy Detector ("the plugin") is a Claude Code plugin by Anas El Husseini. This policy covers both editions: the script edition (repository root) and the directory edition (`directory/meat-proxy-detector/`).

Effective date: 2 December 2026 (updated for version 1.2.0: Codex history).

## Summary

The plugin runs only on your computer. The publisher does not collect, receive, store or share any of your data. The plugin has no server, makes no network requests and has no telemetry.

## Data the plugin reads

| Data | Where | Why |
|---|---|---|
| Your Claude Code session files | `<config>/projects/*/*.jsonl`. `<config>` is `CLAUDE_CONFIG_DIR`, or `~/.claude`. | To find your prompts, interrupts, tool rejections and answers to Claude's questions, and to score them |
| Your Codex session files | `<codex>/sessions/*/*/*/rollout-*.jsonl` and `<codex>/archived_sessions/`. `<codex>` is `CODEX_HOME`, or `~/.codex`. | The same, for your Codex sessions. Agent-spawned (subagent) threads are skipped. |

The plugin reads only the date range, projects and agents (`--source`) that you select. It does not read Cursor or Antigravity data.

## Data the plugin writes

All files stay on your computer, in `<config>/meat-proxy-detector-reports/` when the skill runs in Claude Code, or in `~/.meat-proxy-detector/reports/` when it runs in another agent (Codex, Cursor, Antigravity):

| File | Content |
|---|---|
| `<timestamp>/data.json` | Counts, scores and up to 150 prompt samples (parts of your prompts) |
| `<timestamp>/judgments.json` | Claude's scores and short quoted examples |
| `<timestamp>/report.html` | The report. It contains parts of your prompts. |
| `<timestamp>/card.svg` | The share card: only scores, dates and the prompt count, with no prompt text |
| `history.jsonl` | Your past scores, for the trend |
| `engine/engine-<version>.py` | Directory edition only: the analysis engine that Claude generates from the plugin's spec |

The plugin never deletes these files by itself. You can delete them at any time.

## Data shared with Claude

For the judgment metrics, the plugin gives up to 150 prompt samples to the AI agent that runs the skill, in your own session (for example Claude in Claude Code, or the model in Codex, Cursor or Antigravity). That agent's own terms and privacy policy cover that session. The publisher does not see it. With `--quick`, no prompt samples are given to Claude.

## Data shared with the publisher or third parties

None. The plugin does not send data to the publisher or to any third party. If you share a report or a score card, you choose what to share. Review a report before you share it, because it contains parts of your prompts.

## Retention

The publisher retains no data. Local files stay until you delete them.

## Children

The plugin is a developer tool. It is not intended for people under 18.

## Changes

Changes to this policy are published in this file, with a new effective date. The repository's commit history shows every change.

## Contact

Open an issue at https://github.com/linostar/meat-proxy-detector/issues.
