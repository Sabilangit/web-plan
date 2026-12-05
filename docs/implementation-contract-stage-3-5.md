# Web Plan Stage 3–5 Implementation Contract

Status: implementation contract for the approved Stage 3–5 work.

## Architecture invariants

- Markdown project documents remain the source of truth.
- The standard-library CLI performs deterministic local checks and safe file operations.
- AI agents facilitate interviews and advisory consistency review; they do not approve documents, decisions, or project readiness.
- Human approval is explicit. No operation changes Git configuration, the index, remotes, or ignore rules.
- Project metadata remains limited to schema/framework version, tier, privacy, approval, and narrowly scoped extensions.
- Existing Phase 1–2 behavior and user changes must be preserved. Template migration, external AI APIs, ZIP export, and automatic code generation are out of scope.

## Stage 3 — Project setup and guided planning

### Behavior

`python -B scripts/web-plan.py init <project-name> --tier Lite|Standard|Full`

- Creates a new directory at `projects/<project-name>` only; names use the existing safe slug alphabet.
- Shows a preview and asks for the exact `CREATE <project-name>` confirmation. `--yes` is an explicit non-interactive confirmation.
- Refuses an existing destination, a symlink/reparse point, or an unsafe template tree. Uses a staging directory and cleans up its own partial output after failure.
- Copies the master template without modifying it. Initializes the progress tracker from the source-of-truth tier matrix: Required is `BELUM DIISI`, Optional remains optional and unfilled, Conditional remains unfilled pending a structured human decision, and N/A is `DILEWATI (TIDAK RELEVAN)`.
- Writes `.web-plan.json` with schema version 2, the version read from root `VERSION`, selected tier, and privacy mode (`local-only` by default). It never writes an approval.
- Does not change `.gitignore`, Git index, remotes, or existing files.
- `new-project.ps1` and `new-project.sh` remain compatible wrappers around the canonical initializer.

### Guided planning

The wizard and agent skill explain the initializer and guide users through tier-specific planning. The agent asks one main question per turn by default, distinguishes facts from assumptions/recommendations, does not invent answers, and changes an approval status only after explicit user approval. No external model API is added.

### Acceptance

- Lite, Standard, and Full initialization produce valid v2 metadata and correct progress rows.
- Existing targets and unsafe paths are rejected without modification.
- A simulated copy/write failure leaves no partial project.
- Wrappers invoke the same implementation and preserve their existing argument forms.
- Initial projects have no approval object and no Git/ignore mutations.

## Stage 4 — Change governance and consistency review

### Deterministic change/impact report

Add a read-only `review` CLI command that combines the existing approval manifest diff with the existing traceability graph. Report changed paths, current IDs declared in changed files, reachable downstream IDs/documents, and the relationship/reason for each impact. Modified or deleted documents whose prior IDs cannot be recovered from the manifest are explicitly marked as incomplete historical impact; the report must not infer missing edges.

The existing `changes`, `impact`, approval, and traceability commands retain their behavior.

### Markdown lifecycle records

- Add append-only decision lifecycle events to `15-decision-log.md` and change-request/event tables to `16-change-log.md`.
- Stable identifiers are `DEC-<digits>`, `CR-<digits>`, `DE-<digits>` (decision event), and `CE-<digits>` (change event). Existing IDs are preserved and never renumbered.
- Decision states: `PROPOSED`, `UNDER_REVIEW`, `APPROVED`, `REJECTED`, `SUPERSEDED`.
- Change states: `PROPOSED`, `UNDER_REVIEW`, `APPROVED`, `REJECTED`, `APPLIED`, `CANCELLED`, `CLOSED`.
- State is derived from append-only events. Allowed transitions are validated; approval and application are separate events. Approval events require a human approval reference, and applied events require implementation/verification evidence. Do not invent approver identity.
- Existing projects without the lifecycle sections remain readable. The review/readiness report identifies missing or legacy lifecycle evidence rather than silently treating it as complete.

### Agent-mediated consistency review

Update the Web Plan skill and a reusable review prompt/checklist to request evidence-backed findings only: source path/line or stable ID, short quote, issue, severity, uncertainty, and recommendation. The reviewer is advisory and does not edit documents or metadata. No runtime AI API is introduced.

### Acceptance

- Impact findings are explainable and traceable to declared edges.
- Missing historical IDs/edges are reported as limits, not fabricated.
- Invalid event IDs, duplicate IDs, invalid states, and illegal transitions are detected.
- Unresolved review/approval/application events prevent a handoff-ready state.
- No review command writes to project files.

## Stage 5 — Verified local handoff and compatibility evidence

### Preflight

The handoff preflight uses `evaluate_readiness` as the authority for `BLOCKED`, `NEEDS REVIEW`, and `READY`, with lifecycle findings integrated into that report. A separate command must not redefine READY. It requires current approval, the relevant lifecycle to be reviewable, and all existing validator/privacy/traceability rules to pass.

### Folder package

`python -B scripts/web-plan.py handoff <project-path> <destination>`

- Prints a preview of included/excluded paths and preflight findings.
- Requires READY and exact `CREATE HANDOFF <destination-name>` confirmation; `--yes` is an explicit non-interactive confirmation.
- Refuses an existing destination, unsafe destination paths, and destinations inside the source project.
- Stages the package beside the destination, verifies the completed inventory and SHA-256 manifest, then publishes it. Failure removes only the staging directory created by this command.
- Includes approved, tier-relevant planning documents, `progress/PROGRESS.md`, prepared `assets/`, an available traceability graph, and a generated handoff README/manifest with framework version, tier, source fingerprint, readiness evidence, and file hashes. It does not copy `.web-plan.json` approval identity, the whole project, caches, Git data, or `references/` by default.
- `verify-handoff <package> --source <project>` checks package hashes and inventory, then confirms the current source project remains READY with the recorded fingerprint. Without `--source`, it verifies the package only.
- The manifest is not digitally signed; matching hashes verify consistency against that manifest, not package authorship or authenticity.
- High-confidence secret findings block handoff. Source files are never silently edited, redacted, or deleted. The report states that scanning cannot guarantee detection of every secret.
- ZIP is not implemented unless the folder workflow is complete and ZIP can be independently verified.

### Compatibility evidence

The compatibility contract distinguishes instruction presence, repository CLI/fixture checks, and actual agent-run tests. External-agent compatibility is never inferred from instruction-file presence. Agent-run claims require a dated record with framework version, agent/version, scenario, and observed result. No agent-run-tested claim is made unless that test actually ran.

### Acceptance

- Handoff preview matches the package contents.
- Non-READY projects cannot produce a package.
- Existing destinations and source-contained destinations are rejected without modification.
- The source project is unchanged after success or failure.
- Package hashes and inventory verify; source verification reports separately whether it was requested. No secret values or approval identity are copied.
- Compatibility output reports only evidence present in the repository.

## Integration and verification

1. Run the existing full unit suite before and after the implementation.
2. Add focused tests for initializer safety, lifecycle parsing/transitions, change-impact reporting, readiness integration, handoff packaging, compatibility evidence, and CLI behavior.
3. Use temporary directories for all project writes and failure injection.
4. Run end-to-end flows for all three tiers; a handoff test must explicitly create a ready project and verify package contents and source no-write.
5. Run CLI smoke tests, documentation/fixture consistency checks, `git diff --check`, and inspect `git status --short` plus the complete diff.
6. Preserve all pre-existing worktree changes. Do not stage, commit, push, create a branch, or modify Git configuration.
