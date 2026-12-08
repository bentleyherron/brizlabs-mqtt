# Contributing

Problems and ideas are welcome as [issues](https://github.com/bentleyherron/brizlabs-mqtt/issues).
For a set that misbehaves, its firmware version and the MQTT messages around the
problem say the most.

## Changes

```bash
uv venv --python 3.14 && source .venv/bin/activate
uv pip install -r requirements_test.txt
ruff check . && ruff format --check . && mypy && pytest
```

A pull request runs the same checks, with hassfest and the HACS action.

- `protocol.py`, `catalog.py` and `look.py` import nothing from Home Assistant. Keep what
  can be decided without it there, and test it there.
- What a set does is only known from watching one. Say in the pull request what was tried
  on hardware, on which firmware, and what was not.
- A change that someone using the integration will notice gets a line in `CHANGELOG.md`.

## Releases

Set the version in `manifest.json`, add its section to `CHANGELOG.md`, and run the
Release workflow on `main`.
