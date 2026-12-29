# 1.x bootstrap and acceptance

This directory mirrors the updater, update guide and migration test from the 1.0.0 payload. Use this helper for the explicit stable transition. Keep the original preview helper for existing preview installations. For a pinned feed use the full commit in the raw GitHub URL as the feed argument. Do not run different helpers against a migrated root.

Run from repository root on Linux with Python 3.12, venv and pip. Independently verify the repository revision and digests before running any package code.

```sh
(cd channels/stable && sha256sum -c mcp-dot-feedback-1.0.0.tar.gz.sha256)
python3 -IB updater/v1/check_updates.py channels/preview/mcp-dot-feedback-0.9.0b6.tar.gz channels/stable/mcp-dot-feedback-1.0.0.tar.gz "$(cut -d' ' -f1 channels/stable/mcp-dot-feedback-1.0.0.tar.gz.sha256)"
```

The test installs in temporary private directories. A selector change stages the supervisor and paired skills. Keep the previous instance until the operator verifies handoff. Never transfer credentials or pending grants. A host that cannot supply native context, separate Engram sources and a verified operator must report incomplete coverage. A provider with an empty model catalog cannot pass the readiness gate.

Promotion requires a fresh live task with one dispatch, scoped context, a routed dialog, independent review, same-task continuation and confirmed receipt. An offline fixture or successful installation alone cannot satisfy this gate.

## Combined offline regression

After digest verification run the following from the repository root. Keep the private temporary directory outside your project. No real prompt, credential, authorization or client process is involved.

```sh
set -eu
umask 077
repo=$PWD
lab=$(mktemp -d)
tar -xzf channels/stable/mcp-dot-feedback-1.0.0.tar.gz -C "$lab"
cd "$lab/mcp-dot-feedback"
sha256sum -c --quiet SHA256SUMS
sh install.sh "$lab/venv"
"$lab/venv/bin/python" -IB "$repo/updater/v1/acceptance.py"
```

## Live checklist

1. Check the pinned runtime, fresh PI session, available model and provider response independently. An empty catalog stops the run. A model listed in the catalog can still lack access.
2. Check the active memory tools and project binding from inside the agent. Record only state and scope. Confirm native input and PC context at greeting, then all three sources on activation, dispatch, review and continuation.
3. Use one approved synthetic task through the registered operator. Require a question, a routine permission if policy triggers it and a predictable result. Never weaken policy or authorize based on a notification.
4. Measure each receipt separately. Record a delay when a recipient is already busy. Check one attempt, one resumed job and the final result independently. Treat a missing permission prompt as untested.
5. Preserve unresolved evidence. Do not resend a job or migrate its grants. Promote the exact bytes only after acceptance.

## Candidate 2

Use the helper from this exact revision. The beta 6 linked path now accepts multiple completed tasks. It validates the original operator, signed executable, runtime inventory, private journal and project. Include --project with the canonical project directory on apply and rollback. See [the update guide](updates.md). Do not remove the earlier instance. It owns the live queue and dialog directory. The candidate cannot move the agent to a different session.

## Candidate 3

A linked upgrade can now verify an earlier accepted receipt after additional completed local turns or a model selection in the same session. The saved file prefix must match exactly. A broken chain, unfinished turn or unverified live session blocks the handoff. Fresh tasks still require their own complete evidence. Follow the candidate 2 upgrade steps with this revision and its checksum.

## Candidate 4

The outer release tag and candidate.json identify RC4. The CLI version stays 1.0.0. Only for the exact RC3 package use the RC4 helper with check --force --rc4 and apply --rc4 --idle --confirm 1.0.0 --sha256 DIGEST --project PROJECT. Roll back this same-version upgrade with rollback --from-rc4 --idle --confirm 1.0.0 --project PROJECT. Use the regular route for beta 6.

Run project_link.py prepare --project PROJECT from the active package before delegation. With previous maintenance authorization append --repair-codex to reconcile an obsolete Store path on an idle linked installation. The original operator, verified newer executable, backup, intact receipts and matching live session are required. Unresolved work or return failures block new dispatches. See [the update guide](updates.md). No synthetic wake is generated.

## Candidate 5

The live terminal check now operates on an in-memory read-only snapshot. It releases the SQLite reader before inspecting the terminal and rejects changes to jobs, receipts or database identity during observation. Routine supervisor counters can advance.

Use this revision's updater/v1/update.py for the exact RC4 installation. Run check --force --rc5 and apply --rc5 --idle --confirm 1.0.0 --sha256 DIGEST --project PROJECT. Use rollback --from-rc5 --idle --confirm 1.0.0 --project PROJECT to return to RC4. The CLI stays at 1.0.0. See candidate.json for the revision. Earlier same-version candidates require the matching intermediate helpers from their own tags.

## Candidate 6

This prerelease handles verified Gentle Shell 5.4.0 and 5.6.1 bundles with Pi 1.6.0 on Linux x64. Fresh routed work can wake an idle supervisor immediately. The pairing extension observes pending confirmations through the native session feed and retains the Herdr signal. These notifications never approve an action. Existing tabs keep their loaded extensions. Use a fresh authorized session for new behavior after settling any outstanding work.

Use this revision's updater/v1/update.py for an exact RC5 installation. Run check --force --rc6 followed by apply --rc6 --idle --confirm 1.0.0 --sha256 DIGEST --project PROJECT on the original operator with a verified feed. Roll back with rollback --from-rc6 --idle --confirm 1.0.0 --project PROJECT. The CLI remains 1.0.0. Verify revision 6 in candidate.json. Use only in an isolated test installation. Live delivery and recovery are still being evaluated.

## Candidate 7

The readiness check requires exactly one standalone receipt line on screen. An inline mention in the TUI no longer hides a valid final reply. Native session, request, target, timing and duplicate checks remain mandatory. A live dialog can shorten the supervisor wait without granting any permissions.

For a settled, linked RC6 installation use the matching updater from this branch. Use check --force --rc7 and apply --rc7 --idle --confirm 1.0.0 --sha256 DIGEST --project PROJECT with a verified feed in the original operator. Roll back with rollback --from-rc7 --idle --confirm 1.0.0 --project PROJECT. Verify revision 7 in candidate.json. Never replay a pending delivery. This is a prerelease.
