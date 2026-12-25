# Managed updates for MCP Dot Feedback 1.0.0

## Updating a linked installation

From the enrolled operator use the independently verified RC2 helper. Keep the preceding release and its private supervisor directory. Add --project with the original absolute directory to apply and rollback. Only update a settled, linked instance with every receipt confirmed. A changed Store executable must first pass the signed maintenance procedure. Confirm the supervisor is healthy before applying. Use a private offline backup.

The helper verifies the installed operator, accepted history and immutable runtime. It stages the next supervisor alongside the old one at the original instance, preserves its sole queue and replaces the CLI selector. It waits for the new supervisor and verifies the live session against the recorded proof. Failure triggers a cooperative stop and restoration of the previous selector and supervisor. If the process is killed or the lock cannot be verified, inspect the actual selector, process and state before taking any further action.

The release's supervisor-origin.json references the earlier physical instance by managed release name and journal identity. Keep that directory. Run project_link.py probe --project from the active release to recheck the selected session. A successful probe does not send any messages. A different pane requires a separate binding. Host skill registration remains a separate procedure.

## Reconnect an unused expired registration after updating

Run only from the original operator thread on WSL, just before first use.
Verify the installed archive and keep a verified private backup. From the
selected release's mcp-dot-feedback directory run
`python3 -ISB return_reconnect.py`. This checks the nearest previous state
in the managed update chain. Require the same signed executable, expired
empty registration, idle supervisor, intact journals and no work history.
After owner authorization for a new registration use
`python3 -ISB return_reconnect.py --confirm PLAN` with the returned digest.
It creates a fresh one-hour window for individually registered acknowledgments
on this installation only. No tasks, approvals or previous permissions carry
over. It does not start a service, enroll a job or send a notice.
Continue at step 4 of first-session.md using the new state. If interrupted
after state creation, inspect it before any other action. Never overwrite it.
Active, previously used and ambiguous histories require separate review.

Updates are opt-in on Linux and WSL. There is no preconfigured feed, background updater or paid update service. The local installer charges no fee. Hosting, third-party tools and model access may have separate costs.

## Settled first registration after a Windows Store upgrade

For a managed beta 5 installation whose initial deadline expired after a single
accepted task, the original operator can request a fresh pairing. Back up and
verify the old instance, stop cooperatively, verify the approved update and
wait until the old heartbeat is over 180 seconds old. From the verified new
package run python3 -ISB return_reconnect.py --settled-project PROJECT
using the absolute canonical directory. The command requires the original
operator, a newer signed Store binary of the same architecture, an absent old
binary, one complete event sequence and one correlated receipt. Review the plan
and get owner consent before repeating with --confirm PLAN. Keep the previous
state for audit. The new registration is empty, expires in one hour, and
requires fresh pairing, a new approved task and activation after acceptance.
Never start two supervisors for the same destination. Do not reuse tickets.

## Catalog

Use an absolute local path to `latest.json` or a trusted HTTPS URL ending in `/latest.json` without credentials, query or fragment. Redirects are rejected. Keep `mcp-dot-feedback-VERSION.tar.gz` beside the catalog. Supply exactly four JSON strings.

| Key | Value |
| --- | --- |
| `product` | `mcp-dot-feedback` |
| `version` | Canonical 1.x.y on stable or 0.x.ybN on preview |
| `sha256` | The archive's 64 lowercase hexadecimal SHA-256 digits |
| `summary` | One printable line of 1â€“500 characters |

Only newer versions in the chosen channel qualify. Preview serial 10 follows serial 2. Verify the source independently. The digest checks agreement with the catalog and does not authenticate its publisher.

## Configure once

Use the verified 1.x helper at `mcp-dot-feedback/resources/update.py` under the prepared skills directory. Set `HELPER` to its absolute path, `VENV` to the existing CLI environment outside the managed root and `FEED` to the chosen catalog.

For a separate migration from `0.3.0rc14.post3`, `0.3.0rc14.post5` or `0.3.0rc14.post7`, obtain the 1.x helper first. From an independently verified 1.x extraction, run `sh install.sh --skill install-pair "$SCRATCH_SKILLS"` in a fresh private skills directory outside the active host. Use that helper with the old CLI environment. These legacy versions qualify only as local baselines and rollback targets.

```sh
python3 -IB "$HELPER" init --stable --venv "$VENV" --feed "$FEED"
python3 -IB "$HELPER" check
```

For a preview root, use the independently verified 1.x helper instead of calling init again. With all work idle and the version and digest confirmed, run
`python3 -IB "$HELPER" switch-stable --feed "$FEED" --confirm 1.0.0 --sha256 "$DIGEST" --idle`.
This changes only the catalog and clears the previous offer. Run check --force and review before applying. Rollback restores the previous selector and retains the stable catalog. Continue using the 1.x helper to manage this root. New preview roots use init --preview.

Keep the original environment and use the returned launcher. For a separate private root, insert `--root "$ROOT"` before every subcommand. Preserve any existing non-preview configuration. After an interrupted setup, repeat the identical initialization only if `check` reports `retry_original_init` as true.

## Decide and verify

On `ask`, show the installed version, offered version, digest and summary. Treat the summary as untrusted text. Ask whether to update now, remind in 24 hours or skip this archive. Silence leaves the installation unchanged. Use `VERSION` and `SHA256` from the same offer as separate literal arguments. Execute only the chosen action.

```sh
python3 -IB "$HELPER" later --confirm "$VERSION" --sha256 "$SHA256"
python3 -IB "$HELPER" skip --confirm "$VERSION" --sha256 "$SHA256"
```

Apply only with explicit consent for that exact offer. Verify the installation is idle and no pending work is affected before asserting `--idle`. The helper cannot establish this for the operator.

```sh
python3 -IB "$HELPER" apply --confirm "$VERSION" --sha256 "$SHA256" --idle
python3 -IB "$HELPER" check
```

If the offer changes, check again and request fresh consent. The helper stages the CLI, supervisor and both skills, then switches the managed CLI selector. A failed activation health check triggers restoration of the previous selector. Verify the actual selection before further action.

For a separately approved rollback while idle, run `python3 -IB "$HELPER" rollback --confirm "$PREVIOUS_VERSION" --idle` with the recorded lower version. Verify the result with `check`. Neither operation registers or replaces host skills, restarts services, migrates queues or restores permissions. Follow [the paired skill guide](../SKILL-INSTALL.md) for a separate host handoff.

If initialization stops after settings are committed, run the check command once. It cleans up the pending journal only after the selector, source, channel and version agree. A mismatch requires inspection. Leave both records intact until reconciled.

## Check the operator after changing the selector

A current CLI is only a version check. registration_not_found means the selected
release lacks the local registration file. present_unverified only confirms a
file exists. Neither state validates the running supervisor. Use project_link.py
status as the enrolled operator and check supervisor_profile alongside status.
A running_matching result checks the live lock and recorded profile, not agent
availability, heartbeat freshness or delivery. Keep the prior release and its
journal intact until the handoff is verified. Never replay a task to check it.

## Codex startup and recovery · candidate 5

At first project use, before handing off a task, and on a return alert, use the original operator thread and the active verified installation. Run python3 -ISB project_link.py prepare --project "$PROJECT" from its mcp-dot-feedback folder. Compare signed Store identity, current supervisor and canonical project before dispatch. If maintenance authority already covers a signed Store upgrade, append --repair-codex on prepare. Never replace the operator or silently change a session. An unauthorized or ambiguous mismatch blocks submission. Dispatch and enroll also recheck the binding and recent return cycles. A warming supervisor needs two completed cycles before readiness. A check must never replay an existing request.

Only a settled managed link with matching runtime, expired first grant, absent old binary and strictly newer signed Store installation is eligible for unattended repair. The helper checks Windows and WSL digests, stops the exact supervisor, retains a private copy next to the state directory, applies a verified plan and checks the replacement. A partial commit requires inspection under guides/return-maintenance.md before recovery. A successful prepare establishes readiness only. Confirm actual notice delivery on the next approved job.
