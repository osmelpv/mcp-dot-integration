# 1.x bootstrap and acceptance

This directory mirrors the updater, update guide and migration test from the 1.0.0 payload. Use this helper for the explicit stable transition. Keep the original preview helper for existing preview installations. For a pinned feed use the full commit in the raw GitHub URL as the feed argument. Do not run different helpers against a migrated root.

Run from repository root on Linux with Python 3.12, venv and pip. Independently verify the repository revision and digests before running any package code.

```sh
(cd channels/stable && sha256sum -c mcp-dot-feedback-1.0.0.tar.gz.sha256)
python3 -IB updater/v1/check_updates.py channels/preview/mcp-dot-feedback-0.9.0b6.tar.gz channels/stable/mcp-dot-feedback-1.0.0.tar.gz "$(cut -d' ' -f1 channels/stable/mcp-dot-feedback-1.0.0.tar.gz.sha256)"
```

The test installs in temporary private directories. A selector change stages the supervisor and paired skills. Keep the previous instance until the operator verifies handoff. Never transfer credentials or pending grants. A host that cannot supply native context, separate Engram sources and a verified operator must report incomplete coverage. A provider with an empty model catalog cannot pass the readiness gate.

Promotion requires a fresh live task with one dispatch, scoped context, a routed dialog, independent review, same-task continuation and confirmed receipt. An offline fixture or successful installation alone cannot satisfy this gate.
