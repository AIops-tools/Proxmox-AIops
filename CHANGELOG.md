# Changelog

## v0.16.3 — 2026-12-29

- Add bounded `secret set --stdin` input, retain hidden prompts and legacy `--value` compatibility, and warn about command-line exposure on stderr. Reject invalid or conflicting stdin before unlocking the credential store.
- Default current setup examples to TLS certificate verification and clarify encrypted-store scope and legacy plaintext cleanup.
- Clarify current audit persistence boundaries and retain historical verification evidence.

- Add layered PR/push CI, weekly full/compatibility runs, and full release checks with verified wheel artifacts.

## v0.16.2 — 2026-12-27

- Fixed execution failures and unknown outcomes being returned with a successful MCP envelope. Governance completes on the original result before one SDK conversion; the operation executes once.
- Explicit legacy list/text failure carriers preserve JSON shapes while recording truthful error/unknown audit summaries and avoiding false undo records. Ordinary business lists, nested item errors and literal text remain successful.
- Added direct and actual stdio regressions for outcome flags, audit results, a single durable intent, one execution, success boundaries and raw value compatibility. Authorization, durable-intent enforcement, budgets and undo policy are unchanged.

## v0.16.1 — 2026-11-14

- Explain that `next_vmid` is an unreserved candidate and document its result in the MCP description.

## v0.16.0 — 2026-10-30

### Security and observability (BREAKING)
- **BREAKING:** Writes now require a durable audit intent before contacting the upstream platform. If the audit database cannot accept the intent, the write fails closed; a failed final audit update leaves an unresolved `pending` intent.
- Real writes now commit a durable `pending` audit intent before the upstream call. If audit storage is unavailable, the write does not start; a failed final update leaves a visible pending intent and blocks further writes in that process.
- Audit rows retain outcome metadata instead of full business responses. `AIOPS_WORKFLOW_ID` links calls across a workflow; optional `AIOPS_TELEMETRY=1` emits metadata-only JSON events and `AuditEngine.health()` reports audit failures and pending intents.


## v0.15.0 — 2026-10-15

### Fixed
- The MCP server moved from a top-level `mcp_server` package to
  `proxmox_aiops.mcp_server`. Every AIops tool used to ship its own top-level
  `mcp_server`, so installing two of them into one environment merged the two
  into one package: `proxmox-aiops-mcp` could start another tool's server, and
  `proxmox-aiops undo` wrote audit and undo rows into the other tool's home
  directory. Installs through `uvx`, the Claude Code plugin or the OpenClaw
  bundle were isolated and unaffected. The `proxmox-aiops-mcp` command is
  unchanged; only code that imported `mcp_server` directly must now import
  `proxmox_aiops.mcp_server`.

## v0.14.0 — 2026-10-15

### Added
- MCP tool annotations derived from each tool's governance `risk_level`, so
  clients can gate approval from `tools/list` alone. `low` tools advertise
  `readOnlyHint: true`; every other tool advertises `readOnlyHint: false` and
  `destructiveHint: true`. The `medium` tier includes deletes and hard
  power-offs, so a tool is never advertised as non-destructive on the strength
  of its tier. `idempotentHint` only repeats an explicit declaration. The exact
  level is published in `_meta` under `io.github.AIops-tools/riskLevel`. These
  are hints for the client; audit and undo are unchanged.

## v0.13.3 — 2026-09-15

### Fixed
- CLI commands that read the engine without calling an MCP tool now write an
  audit row, as every MCP call does: they run through the same `@governed_tool`
  harness, budget and runaway guard included. Before, an operator's CLI reads
  left no trace in `audit.db`, contrary to the documented guarantee that MCP
  and CLI are audited alike. A test fails if any engine command escapes it.

## v0.13.2 — 2026-09-12

### Changed
- **The ClawHub bundle plugin moved from `@aiops-tools/proxmox-aiops` to
  `@zw008/proxmox-aiops`**, matching the publisher the skill has always been under.
  ClawHub cannot move a package between scopes — the scope is the publisher
  identity — so this is a republish under the new name; the old name is
  withdrawn. Install with:
  `openclaw plugins install clawhub:@zw008/proxmox-aiops`. Nothing about the Python
  package, the CLI, the MCP server or the Claude Code plugin changes.

## v0.13.1 — 2026-09-12

### Added
- **The OpenClaw install path is documented.** The ClawHub bundle channel went
  live but neither the README nor this skill said how to install from it:
  `openclaw plugins install clawhub:@aiops-tools/proxmox-aiops`. States the `uvx`
  prerequisite (without it the skill installs but reports `Visible to model:
  no`) and that the MCP server is pinned to this exact release.
- **Where an exported master password lives** is now stated next to the
  instruction to export it: readable by every process the shell starts, and
  kept in shell history.

## v0.13.0 — 2026-09-12

### Added
- **Installable as a Claude Code plugin.** `.claude-plugin/plugin.json` plus a
  root `.mcp.json` make this repo a plugin, so `/plugin install proxmox-aiops@aiops-tools`
  delivers the skill and registers the MCP server in one step. The server is
  pinned to the exact package version the manifest declares, so an audit row
  stays traceable to the code that produced it. Nothing about the tool itself
  changed — the CLI and the standalone MCP server work exactly as before.
- **Installable from ClawHub as an OpenClaw bundle plugin** (`@aiops-tools/proxmox-aiops`): one install delivers the skill *and* its MCP
  server, pinned to this exact release. `clawhub.ai/plugins`.

### Fixed
- **The skill was invisible to the model in OpenClaw.** Its metadata
  declared `requires.config` (OpenClaw reads that as config *keys*, not file
  paths, so it can never be satisfied), `requires.env` and `requires.bins`
  naming our own CLI — which a plugin user never has on PATH — plus a
  `primaryEnv` that turned a config path into an API-key prompt. Measured on
  OpenClaw 2026.6.35: `Visible to model: no`. It now requires
  `anyBins: [proxmox-aiops, uvx]` — either one suffices — with every variable kept
  in `optional.env` (still declared, no longer a load gate), which the same
  command reports as `Visible to model: yes`.
## v0.12.0 — 2026-08-10

### Fixed
- **An undetermined outcome no longer exits as a plain failure.** A write whose response was lost carries *both* `error` and `outcomeUnknown`, and the harness deliberately judges unknown first when writing the audit row — the change may have taken effect, so a blind retry could apply it twice. The CLI guard judged `error` first, so the audit said "may have taken effect" while the exit status told a script it had not happened. The two layers now agree (exit 2, not 1), and a test pins the ordering so it cannot silently flip back.

## v0.11.0 — 2026-08-03

### Fixed
- **`undo apply` replays against the target the original write ran on.** It dispatched the inverse against whatever target the *caller* named — in practice the config's first entry — while the write's own target sat unused in the undo record. On a multi-target config the inverse therefore ran against the wrong host; it only looks harmless because the resource usually is not there, but two hosts holding the same name and the inverse **succeeds on the wrong one, silently**. An explicitly named target still wins. Line-wide: all 24 copies had the identical defect. Caught live in container-host-aiops, where a stop recorded against a Podman target replayed against a Portainer one.

## v0.10.0 — 2026-08-02

### Fixed
- **`ha_status` no longer reports HA as configured on every cluster.** `configured` was a truthiness test on the returned list, but a quorate cluster always answers `/cluster/ha/status/current` with a synthetic `quorum` row — plus `master`/`lrm` rows once the HA stack has ever run — even with zero HA resources defined. It is now decided by the presence of `service` entries, and the not-configured case explains that the remaining rows describe the HA stack itself. Live-verified on a real 2-node PVE 8.4.19 cluster in both directions. The CLI still prints the stack rows in that case: "no quorum on node X" arrives on the quorum row, not on a service.

### Added
- HA status entries expose `state` and `requestState` as fields. A service's desired/actual state was previously reachable only by parsing the human `status` string (`"vm:900 (pve1, started)"`). The keys are present, null-valued, on rows that have no state.

## v0.9.0 — 2026-08-02

### Changed (BREAKING)
- **Requires MCP SDK 2.0** (`mcp[cli]>=2.0,<3.0`). `mcp.server.fastmcp` no longer exists in 2.0; the server is now built with `MCPServer` and reports its package version in the stdio handshake.

### Fixed
- **`undo apply` works from the CLI.** Every write tool is imported lazily inside its own CLI command, so a CLI-driven undo ran in a process where the inverse tool was never registered and failed with "inverse tool is not registered" — for every write tool. Only the MCP entry point, which imports the whole server, worked.

### Fixed (BEHAVIOUR CHANGE)
- **A task UPID is no longer treated as success.** Proxmox's mutating endpoints are asynchronous — they answer 200 with a UPID *before* the operation runs — so every write now resolves the task's real `exitstatus`. A task that failed raises (audit `error`, no undo token); one still running or unreadable is marked undetermined (audit `unknown`, undo `effect_verified=0`). Live-verified against Proxmox VE 8.4.19: a start that died with "QEMU exited with code 1", a shutdown that timed out, and a backup that ended in "job errors" had all been recorded `status=ok` with `effect_verified=1`. Bounded by `PROXMOX_TASK_WAIT_SECONDS` (default 20s; `0` never waits).
- **The CLI no longer prints success for a failed or refused write.** Governed twins return `{"error": ...}` rather than raising, and no command inspected the result: a refused disk shrink printed a green "Resized ..." line and exited 0. Every governed-twin call now goes through `checked()` — errors exit 1, an undetermined outcome exits 2 (`EXIT_UNDETERMINED`) with a yellow line and the UPID to poll.
- Harness (line-wide): an undetermined outcome is audited `unknown` whether or not the payload also carries an `error`. It was previously only classified when an `error` key was present, so a write that looked successful but was not yet confirmed was audited `ok`.
- `TaskFailed` messages now reach the caller intact instead of collapsing to "operation failed" — the node's own reason is the diagnostic.

## v0.8.0 — 2026-07-21

### Changed
- CLI `--dry-run` previews for the remaining write commands now route through the governed twin (run the guards, land an audit row) instead of a static unaudited banner.

See RELEASE_NOTES.md for detail.


## v0.7.0 — 2026-07-21

### Changed (BREAKING)
- **Removed the authorization layer** — read-only mode, the approver gate, and rules.yaml deny are gone. The skill no longer decides read vs write; that is the agent's judgement or the connecting account's permissions. `<PREFIX>_READ_ONLY` now has no effect (a startup warning is logged); `<PREFIX>_AUDIT_APPROVED_BY`/`_RATIONALE` are optional audit annotations.
- The retained guarantee is **unbypassable audit over MCP and CLI alike** — no unaudited entry point. Harness = audit + runaway safety guard + undo + sanitize; `risk_level` is a descriptive audit label, not a gate.

See RELEASE_NOTES.md for tool-specific changes.


## v0.6.0 — 2026-07-20

### Fixed
- **Fixes a missing dependency that made the tool unusable as installed.** `proxmoxer` declares no dependencies at all, and its default `https` backend imports `requests` — so a clean install raised *"Chosen backend requires 'requests' module"* on the first connect and could not reach any server.
- Harness: a write whose response is lost is audited `status=unknown`, not `error` — it may have taken effect. Undo tokens gain `effectVerified` (undo.db migrated in place).
- Harness: a dry-run no longer records an undo token, and no longer requires a named approver. Guards now run on the preview path.
- Truncated strings end in an ellipsis instead of being cut silently; error messages are capped at 800 chars, not 300.

See RELEASE_NOTES.md for the full detail.

## v0.4.0 — 2026-07-17

### Added
- **Undo executor**: `undo list` / `undo apply <id>` (CLI + MCP) — apply a recorded replayable inverse; the dispatched inverse is re-gated by its own risk tier; single-use, dry-run, double-confirm, both wrapper + inverse audited.

## v0.3.1 — 2026-07-16

### Fixed
- **`secrets.enc` now follows `PROXMOX_AIOPS_HOME`** (secretstore hardcoded the real
  home directory; config/audit/undo already relocated — found in live verification).
- **Audit fidelity**: failures sanitized into `{"error": ...}` results by the MCP error
  layer are now audited as `status=error` (they previously read as `ok`, hiding failed
  attempts from exception reports), and no undo is recorded for a call that failed.

### Tests
- `doctor` and the `init` wizard are now fully covered (previously ~10–20%); plus a
  regression test for the sanitized-failure audit status.

## v0.3.0 — 2026-07-13

Security-hardening release from a line-wide code review.

### Changed (behavior)
- **Secure by default**: with no `rules.yaml`, high/critical operations now require a
  named approver (`PROXMOX_AUDIT_APPROVED_BY`). A fresh install no longer allows
  destructive writes unattended; `init` seeds a starter `rules.yaml` you can edit,
  and an operator-authored rules file is honoured as-is.
- `__version__` is now single-sourced from package metadata (the previous release
  self-reported a stale version string).
- Sanitize docs no longer overstate scope: it strips control/format characters and
  truncates; semantic prompt-injection resistance must come from the consuming agent.

### Fixed
- CLI exception handling: `storage list/content` without a node and unknown LXC ids now print a one-line error instead of a traceback (duplicate `NodeRequiredError` class removed; `ContainerNotFoundError` handled).
- `vm_snapshot_delete` risk tier raised medium → high (destroys a rollback point; line consistency).
- API connections now carry a 30s timeout.
- All lifecycle write tools accept `dry_run=True` previews.

### Tests
- Governance persistence is now tested against REAL `audit.db`/`undo.db` files
  (write → audit row + inverse undo row with captured prior state).
- The CLI confirmed-write path (dry-run / double-confirm / governed execution) is
  covered end-to-end.
- `pytest-cov` added to the dev dependencies.

## v0.2.1

- Fix: `PROXMOX_AIOPS_HOME` now also relocates `config.yaml` (was hardcoded to `~/.proxmox-aiops`).
- Fix: **CLI writes are now audited + undo-recorded** via the governance path — previously only the MCP tools recorded audit/undo; CLI `manage`/`remediate`/etc. writes now go through the same `@governed_tool` layer (they keep their dry-run + double-confirm). CLI write output is now the governed JSON result. No API/tool changes.


All notable changes to **proxmox-aiops** are documented here. The format is based on
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and this project adheres
to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.2.0] — 2026-06-27

Encrypted credentials, a friendly onboarding wizard, and MCP tools expanded from
**23 → 39**.

### Added
- **Encrypted credential store** — secrets now live in `~/.proxmox-aiops/secrets.enc`
  (Fernet/AES + HMAC, key derived from a master password via scrypt). Nothing is
  written to disk in plaintext; the file is `chmod 600`.
- **Onboarding wizard** — `proxmox-aiops init` collects connection details and your
  API token/password (stored encrypted), then offers a connectivity check.
- **Secret management** — `proxmox-aiops secret set/list/rm/migrate/rotate-password`.
  `migrate` imports a legacy plaintext `.env` and renames it `.env.migrated`.
- **Backups (vzdump)** — `vm_backup`, `backup_list`, `backup_restore`
  (high risk; dry-run + double-confirm; undo-aware).
- **Disk ops** — `vm_resize_disk` (grow-only; refuses shrink), `vm_move_disk`.
- **Cluster** — `cluster_resources`, `node_status`, `task_log`, `next_vmid`.
- **HA** — `ha_status`, `ha_resource_list` (clean "HA not configured" signal).
- **Pools** — `pool_list`, `pool_members`.
- **Firewall (read-only)** — `vm_firewall_rules_list`, `cluster_firewall_status`.
- **Guest agent** — `vm_agent_ping`.

### Changed
- `config.py` resolves secrets from the encrypted store first, then a legacy
  `PROXMOX_<TARGET>_SECRET` env var (with a deprecation warning).
- `doctor` reports encrypted-store presence/permissions and nudges to `init`.
- Dropped the "SKELETON / preview" label from the CLI help.

### Security
- Master password is supplied via `PROXMOX_AIOPS_MASTER_PASSWORD` for the MCP server
  / non-interactive use, or prompted interactively. No tool returns credentials.
  Destructive operations keep dry-run + double-confirm and correct risk tiers.

### Notes
- Still preview/mock-validated — `vm_backup`/`backup_restore` model the documented
  PVE API2 paths; verify against a live cluster. Restore is modeled for QEMU VMs.

## [0.1.0] — 2026-06-22

Initial preview release: QEMU VM lifecycle, snapshots, LXC, cluster/nodes, storage
(23 MCP tools), with the vendored governance harness.

[0.2.0]: https://github.com/AIops-tools/Proxmox-AIops/releases/tag/v0.2.0
[0.1.0]: https://github.com/AIops-tools/Proxmox-AIops/releases/tag/v0.1.0
