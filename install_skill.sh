#!/bin/bash
# Install the tds-roe agent skill (do this once, BEFORE the exam). The skill is the first thing an agent should load.
cd "$(dirname "$0")"
mkdir -p ~/.claude/skills/tds-roe && cp skills/tds-roe/SKILL.md ~/.claude/skills/tds-roe/SKILL.md && echo "Claude Code skill installed: ~/.claude/skills/tds-roe"
if [ -d ~/.gemini ]; then mkdir -p ~/.gemini/commands && printf 'description = "TDS ROE maze: load the skill"\nprompt = """Read ~/roe/skills/tds-roe/SKILL.md, then ~/roe/AGENTS.md, and follow them."""\n' > ~/.gemini/commands/roe.toml && echo "Gemini /roe command installed"; fi
