# intent-guard

`intent-guard` is a Codex skill for investigating tasks, specs, plans, and implementations before execution. It is designed to surface only high-signal issues, keep reruns narrow, and preserve settled decisions instead of rediscovering the same concerns every session.

## Repository Layout

- `SKILL.md`: the skill definition and operating rules
- `agents/openai.yaml`: agent-facing metadata
- `references/`: supporting guidance used by the skill
- `scripts/`: helper scripts for structural analysis and findings comparison
- `tests/`: regression coverage for the helper scripts and behavior contract

## Install

Clone this repository and copy or symlink it into your local Codex skills directory:

```bash
git clone git@github.com:HunterKart/intent-guard.git
mkdir -p "$HOME/.codex/skills"
ln -s "$(pwd)/intent-guard" "$HOME/.codex/skills/intent-guard"
```

If you prefer a copy instead of a symlink:

```bash
cp -R intent-guard "$HOME/.codex/skills/intent-guard"
```

## Run Tests

The helper scripts are covered by the standard library `unittest` suite:

```bash
python3 -m unittest discover -s tests -p 'test_*.py'
```

## Notes

- The skill is designed to work as a standalone folder; it does not depend on a larger monorepo layout.
- The tests resolve paths relative to the checked-out repository, so they should run from any machine after cloning.
