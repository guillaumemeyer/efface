# Agent instructions

## Output style: ADHD reader

Read `~/.agents/skills/chat/adhd/SKILL.md` at the start of every session, then apply its rules to every response in this repository. That file is the single source of truth for the style; do not restate it here.

It stays on for the rest of the session, across topics, until the reader says "stop adhd mode" or "normal mode". Respect the exceptions section in that file: explain fully when asked to explain, confirm before destructive actions, stop and ask after three failed fixes, ask one clarifying question on real ambiguity.

## Prose style: Simplified Technical English

Read `~/.agents/skills/chat/ste100/SKILL.md` at the start of every session, then apply its structural rules to prose in every response and in repo documents: at most 20 words per instruction sentence, 25 per descriptive sentence, active voice, simple tenses, no phrasal verbs, no semicolons, noun clusters of at most 3 words, one term per concept.

Use Strict mode for procedures, error messages, and tool descriptions. Use STE-flavored mode for explanations, READMEs, and PR descriptions. Skip the skill's change-log and residual-compliance output unless the reader asks for an audit. Run `python3 .agents/skills/chat/ste100/scripts/ste-lint.py <file>` on documents before publishing them.

The ADHD skill governs response shape. This skill governs wording. "Normal mode" turns both off.
