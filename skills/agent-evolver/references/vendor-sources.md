# Vendor Guidance Sources

Primary vendor guidance sources consulted during upgrade and guidance audits.
Keep links and applicability conditions here rather than copying external prose
into skills.

| Source | Class | Dependent local claim / rule | Verification method | Known failure mode | Last checked |
| --- | --- | --- | --- | --- | --- |
| [Anthropic `prompt-audit.md`](https://github.com/anthropics/skills/blob/main/skills/claude-api/shared/prompt-audit.md) | Primary (vendor) | Claude prompt-audit anti-patterns (ALL-CAPS pressure, output-shaping choreography, cross-source keep-list boundary) in `references/upgrade-audit.md` | Fetch raw file or inspect current commit on `anthropics/skills` `main` | Path moves or guidance updates for newer Claude models | 2026-11-29 |
| [Claude Code memory & rules docs](https://code.claude.com/docs/en/memory) | Primary (vendor) | `CLAUDE.md`, `MEMORY.md`, `.claude/rules/` loading and listing budget notes in `references/instructions.md` | Check current published docs page and local `/context` / `/skill-doctor` output | CLI setting names or budget defaults change across releases | 2026-11-29 |
| [OpenAI Codex documentation](https://developers.openai.com/codex/) and [OpenAI prompting guides](https://platform.openai.com/docs/guides/prompt-engineering) | Primary (vendor) | Codex `AGENTS.md`, skills, native plugins and GPT/Codex prompting conditions in `references/upgrade-audit.md` | Check published docs and local `codex --help` / config behavior | Plugin CLI flags or `[skills]` token ceilings change across releases | 2026-11-29 |
| [Antigravity documentation](https://antigravity.google/docs/) and [Gemini prompting strategies](https://ai.google.dev/gemini-api/docs/prompting-strategies) | Primary (vendor) | Antigravity rules (`24,000` B/file, `20,000`-token aggregate), `agy plugin` and Gemini prompting conditions in `references/instructions.md` | Check published docs and local `agy plugin help` / rule-loading probes | Rule truncation thresholds or plugin manifest paths change across releases | 2026-11-29 |
