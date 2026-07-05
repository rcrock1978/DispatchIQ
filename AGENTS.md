# DispatchIQ

This is a **Spec Kit (Specify)** project — Spec-Driven Development tooling is installed but no source code, tech stack, or constitution exists yet. The project is in a pre-initialization state.

## Workflow

Development follows the SDD cycle via OpenCode slash commands (`.` separator):

1. `/speckit.specify <description>` — create feature spec in `specs/###-name/spec.md`
2. `/speckit.plan` — generate plan, research, data-model, contracts
3. `/speckit.tasks` — break plan into tasks
4. `/speckit.implement` — execute tasks
5. `/speckit.converge` — check remaining work against spec

## Key facts

- **Feature folders**: `specs/###-feature-name/` at repo root (auto-numbered, 3-digit prefix)
- **Constitution** (`.specify/memory/constitution.md`) must be filled in before committing to a tech stack — it's still a template with `[PLACEHOLDER]` values
- **No root-level `package.json`, `tsconfig.json`, or any build/lint/test config** — these get created per-feature when the tech stack is chosen
- **Only tooling config lives in `.opencode/`** (OpenCode plugin) and `.specify/` (Specify/Speckit). Do not modify these unless instructed.
- **No `.gitignore` at root** — one may need to be created when source files appear
- **AGENTS.md SPECKIT block** (between `<!-- SPECKIT START -->
For additional context about technologies to be used, project structure,
shell commands, and other important information, read the current plan
at specs/001-dispatch-optimizer/plan.md
<!-- SPECKIT END -->
`) is auto-managed by the agent-context extension. Put persistent guidance outside these markers.

## Available commands

| Command | Purpose |
|---------|---------|
| `/speckit.specify` | Create/update feature specification |
| `/speckit.clarify` | Clarify spec requirements |
| `/speckit.plan` | Generate implementation plan + design artifacts |
| `/speckit.tasks` | Break plan into executable tasks |
| `/speckit.checklist` | Generate checklist from context |
| `/speckit.implement` | Execute tasks from tasks.md |
| `/speckit.converge` | Find gaps between spec and current code |
| `/speckit.constitution` | Manage project constitution |
| `/speckit.analyze` | Analyze codebase or feature |
| `/speckit.taskstoissues` | Export tasks to issues |
| `/speckit.agent-context.update` | Refresh the SPECKIT block below |

<!-- SPECKIT START -->
For additional context about technologies to be used, project structure,
shell commands, and other important information, read the current plan
<!-- SPECKIT END -->
