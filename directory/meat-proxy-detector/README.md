# Meat Proxy Detector (directory edition)

A Claude Code skill that answers one question: **are you directing your AI agent, or only relaying messages to it?**

A *meat proxy* is a human who only passes messages between the AI and the world: pastes tasks and errors, types "continue", accepts every default, and adds no judgment. The skill reads your saved Claude Code sessions and scores how much real value your prompts add.

This is the edition for Anthropic's plugin directory. It **ships no executable code**. The full project, with screenshots and the script edition, is at https://github.com/linostar/meat-proxy-detector.

## Output

- An overall **meat-proxy score** from 0 to 100. **100 = fully a meat proxy**, 0 = in full control.
- 10 metric scores from 0 to 100 (higher = better human input): intent clarity, context contribution, own words vs. relay, feedback specificity, decision ownership, steering, critical verification, rubber-stamp avoidance, loop avoidance and scope control.
- A trend against your last comparable run.
- An HTML report and a share card (scores only, no prompt text) with a "Download PNG" button.

## Usage

```
/meat-proxy-detector                     # all projects, last 7 days
/meat-proxy-detector --quick             # automatic metrics only, no prompt samples sent to Claude
/meat-proxy-detector --days 30 --project my-app
```

Other parameters: `--since YYYY-MM-DD`, `--until YYYY-MM-DD`, `--sample N` (default 150).

## What it runs, reads, writes and sends

| Item | Detail |
|---|---|
| Shipped files | `SKILL.md`, the rules (`references/spec.md`), the test cases (`references/test-cases.md`), the HTML report template as a Markdown reference (`references/report-template.md`), and an SVG card template. No scripts, HTML files or binaries. |
| Code that runs | On the first run, Claude writes a Python analysis engine (standard library only, no network access) from `references/spec.md`. The engine writes the HTML report from the template in `references/report-template.md`; the report's small inline script only powers the PNG download, the copy button and the info popovers. Claude runs the test cases against it, and uses it only after all of them pass. The engine is saved as `<config>/meat-proxy-detector-reports/engine/engine-<spec version>.py`. You can read it, and you can delete it at any time; Claude builds it again on the next run. Claude Code asks for your permission before it runs commands, as usual. |
| Reads | Your local Claude Code session files (`<config>/projects/*/*.jsonl`; `<config>` is `CLAUDE_CONFIG_DIR`, or `~/.claude`) and Codex session files (`<codex>/sessions/`, `<codex>/archived_sessions/`; `<codex>` is `CODEX_HOME`, or `~/.codex`). Choose with `--source all\|claude\|codex`. |
| Writes | Reports in `<config>/meat-proxy-detector-reports/<timestamp>/` (`data.json`, `judgments.json`, `report.html`, `card.svg`), the score history `history.jsonl`, and the engine. Nothing else. |
| Sends | No network requests and no telemetry. Up to 150 prompt samples go to Claude in your own session for the judgment metrics. With `--quick`, no samples go to Claude. |

Reports contain parts of your prompts. Do not share them without a review. The share card contains only scores, dates and the prompt count.

Privacy policy: https://github.com/linostar/meat-proxy-detector/blob/main/PRIVACY.md

## Requirements

Claude Code and Python 3.9 or later.

## License

MIT. See `LICENSE`.
