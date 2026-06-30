# claude-skills

A personal collection of [Claude Code](https://docs.claude.com/en/docs/claude-code) skills, organized by category. Each skill is a self-contained folder — browse, grab the one you want, and install it.

## Skills

### 🎭 entertainment
| Skill | What it does |
|---|---|
| [being-korovsky](entertainment/being-korovsky) | Turns Claude into a chaotic-but-productive collaborator — over-scopes everything, panics continuously, swears bilingually, and somehow ships anyway. |

### 🔬 research
| Skill | What it does |
|---|---|
| [trace-paper-followups](research/trace-paper-followups) | Starts from one seed paper and maps what later research did with it — who cites it, who genuinely extends/improves it vs. mentions it in passing, how the notable follow-ups compare, and where to find their code (extracts implementation links from the papers, or says "not found"). |

## Installing a skill

Skills load from a folder whose name matches the skill, with a `SKILL.md` at its root. To install one, copy **its folder** (not this whole repo) into your skills directory:

```bash
# personal (available everywhere):   ~/.claude/skills/<skill-name>/
# or per-project:                    <project>/.claude/skills/<skill-name>/

git clone https://github.com/juliakorovsky/claude-skills /tmp/claude-skills
cp -r /tmp/claude-skills/research/trace-paper-followups ~/.claude/skills/
```

The skill must end up at `~/.claude/skills/<skill-name>/SKILL.md` (e.g. `~/.claude/skills/trace-paper-followups/SKILL.md`). Don't clone the whole repo *into* your skills directory — Claude Code only looks one level deep, so the `entertainment/` and `research/` category folders would hide the skills inside them.

Some skills have extra dependencies; see the skill's own README.

## Layout

```
claude-skills/
├── entertainment/
│   └── being-korovsky/        SKILL.md
└── research/
    └── trace-paper-followups/ SKILL.md + scripts/ references/ evals/
```

The category folders (`entertainment/`, `research/`) are for browsing only — they're not part of any skill's name or install path.

## License

MIT — see [LICENSE](LICENSE).
