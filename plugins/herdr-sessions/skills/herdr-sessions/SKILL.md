---
name: herdr-sessions
description: Start another Claude session in herdr and get woken when it finishes, needs a human or dies. Use when work should get its own session, such as a separate task, repo or branch, or when the operator asks who is working on what or to check the herdr-sessions setup.
---

# herdr sessions

Only need an answer, such as a summary of many files? Use a sub-agent. Is the task fully specified, with no human needed? `claude -p` in a background command is enough. Use a herdr session when the operator may want to watch, answer or take over.

Run `${CLAUDE_PLUGIN_ROOT}/scripts/herdr-sessions`:

- `start NAME --why "one sentence" --brief FILE` hands over work. Add `--repo PATH` when the work belongs to another repo: the session opens in that repo's herdr space, not in yours. Add `--branch NAME` when code will change: the session gets its own herdr worktree in the space of that repo (`--base REF` to build on another branch). `--brief -` reads the brief from standard input. The session sees only the brief: goal, what is known, what "done" means.
- `tree` shows who started whom and what each one does.
- `close NAME` when you have checked its result. The branch is kept.
- `doctor` only when the operator asks to check this setup. Its output says what to tell them.

You own what you start. After starting, do other work or end your turn: you are woken with the result. Don't poll or wait in a loop. Talk to a session with `SendMessage`. When one is done, check the result, then go on with your own task.

Chains have a depth limit. Only the operator decides to raise it, with `limit N`.
