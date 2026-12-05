<!-- deepflow-skills:general-development-rules@1.0.1:start -->
## General Development Rules

This document generalizes the rules used in VoidOre to be applicable to other projects. It is framework and domain agnostic.

## 1. Small but Complete Slices

Every development iteration should choose a functional slice small enough to be fully completed. A slice is considered complete when:
- The code is runnable.
- Appropriate tests or verification steps pass.
- `docs`, `TODO`, and `changelog` are updated to reflect the new state.
- A clean commit is made if the task is finished.

Avoid leaving the project in a "half-written" state unless the task is exceptionally large and clearly phased.

## 2. Read Before You Edit

Before adding or modifying logic:
1. Read the relevant file structure.
2. Identify existing patterns.
3. Determine module boundaries.
4. Edit according to the established style.

Do not impose new styles on a project that already has established patterns.

## 3. Clear Code Over Heavy Commenting

By default, do not add comments to the code. Prioritize self-documenting code through:
- Descriptive function and variable names.
- Appropriate function decomposition.
- Clear contracts and schemas.
- Tests that describe behavior.

If a long explanation is needed, write documentation. Comments should only be used when there is a genuine technical reason.

## 4. Do Not Copy-Paste Legacy Code

Old code should only be used to understand business requirements or algorithms. The correct process when migrating from an old system is:
1. Understand inputs/outputs.
2. Understand business rules and edge cases.
3. Redesign according to the new project's architecture.
4. Write tests to confirm behavior.

Do not bring old styles, abstractions, dependencies, or structures into a new project if they don't fit.

## 5. Contract First, Implementation Second

Every important module should have a clear contract before implementation expands. Contracts can include:
- API/Database/Event/Config schemas.
- Manifests.
- Interfaces/Protocols.
- Type definitions.

Contracts reduce "magic," minimize hardcoding, and allow different components to develop independently.

## 6. Backend/Core Stability Before UI

For projects with a backend or core logic, the core should be stable before expanding the UI. UI development should occur when:
- Core behavior is clear.
- Users genuinely need to interact with or observe the feature.
- Returned data is stable enough.

Do not use the UI to hide an unstable core.

## 7. Separation of Responsibilities

Each layer should have a clear role:
- **Model**: Data storage.
- **Schema/Type**: Contract definition.
- **Service**: Business logic.
- **Route/Controller**: Communication.
- **Worker/Job**: Background execution.
- **UI**: User interaction.
- **Docs**: Long-term explanations.

Avoid bundling everything into one file for short-term speed.

### Dependency Direction Invariants

Layers must declare both an allow-list (what they may call) and a forbid-list (what they must not call). Example invariants:
- **Processor / Orchestrator**: must not begin / commit / rollback transactions directly.
- **Business step**: must not issue SQL.
- **Writer**: may call repositories; must not issue raw SQL.
- **Repository**: owns SQL; must not call orchestration or business rules.
- **Sink**: owns the transaction boundary.
- **Service/domain**: owns business policy; must not render UI.

After any boundary change, agents must audit these invariants explicitly (see Rule 26).

## 8. Logic Belongs Where Decisions are Made

Policies should reside in the layer with enough context to make decisions.
- **Routing/Dispatch Policies**: Reside in the scheduler or control plane.
- **Domain Validation**: Resides in the service/domain layer.
- **Rendering**: Resides in the UI.
- **Execution**: Resides in the worker/agent.

Execution modules should not invent system-wide policies without proper context.

## 9. Explicit Configuration

Anything that changes between environments should be handled via configuration/environment variables. Configuration should:
- Have descriptive names and safe defaults.
- Be documented in `.env.example` or docs.
- Be parsed/validated in one place.
- Not be mixed with business logic.

Do not hardcode tokens, URLs, resource limits, or provider keys.

## 10. Database Changes Require Migrations

If the project uses a database with migrations, every schema change must include a migration.
- Models and schemas must be updated.
- Migrations must be runnable from the current state.
- Read/write paths should be verified.

## 11. Idempotency and Audit

Background tasks (jobs, imports, syncs, etc.) should consider idempotency from the start.
- Does re-running create duplicate data?
- Which key is used for deduplication?
- Where is the raw source data referenced?
- Who or what produced this record?
- Does the error provide enough debug info?

Do not assume a retry is safe without idempotency.

## 12. Risk-Based Testing

Not every line of code needs equal testing, but risky logic must be tested. Prioritize:
- Parsers and normalizers.
- Business rules and permissions.
- Database persistence and migrations.
- Schedulers, queues, and workers.
- Retry logic and idempotency.

### Test Failure Classification

When a test fails, classify the failure before touching production code. The cause is one of:
- Code bug.
- Test assumption wrong.
- Mock shape wrong.
- Real data differs from expectation.
- Database schema differs from assumption.
- Module cache / environment issue.

Do not modify production behavior until the cause is proven. Each classification may lead to a completely different fix.

### Transaction Testing with Rollback

For persistence and integration tests, prefer real database + transaction + rollback over mocking. Pattern:

```
conn = engine.connect()
tx = conn.begin()
try:
    result = subject_under_test(...)
    # inspect SQL, constraints, generated columns, duplicates
finally:
    tx.rollback()
```

Benefits: real SQL, real schema, real constraints, real generated-column behavior, real duplicate behavior — while leaving the database clean. Mocking rarely surfaces issues such as "N business rows collapsed to M physical rows" or "generated column values."

Use mocking only when rollback testing is genuinely infeasible, and document why.

## 13. Documentation is Part of the Code

Update documentation when changes affect:
- Architecture or API (public/internal).
- Worker contracts or deployment.
- Configuration and operational flows.
- Coding conventions.
- Asset organization, packaging, or generated-output behavior.

Asset-heavy projects should also follow [Assets Management Rules](assets-management-rules.md).

## 14. TODO Reflects Reality

The `TODO` list is the operational state of the project. Tick items only after they are tested. Add new items as real work arises, and note or remove items that are no longer applicable.

## 15. Small and Clean Commits

Commits should correspond to a clear meaning. Before committing:
- Review `git status` and file diffs.
- Stage only files related to the specific task.
- Run relevant tests.

## 16. Do Not Revert Others' Work

If the worktree has changes that aren't yours:
- Read them if they affect your task.
- Work alongside them.
- Ignore them if unrelated.
- Ask if there is a conflict you cannot resolve.

## 17. New Infrastructure Only When Necessary

Do not add new infrastructure (Redis, RabbitMQ, etc.) just because it sounds professional. Only add them when there is a clear signal:
- Database queue bottlenecks.
- Genuine need for distributed locks or caching.
- Log/telemetry volume exceeds current capacity.
- Search/query requirements are not met.

## 18. UI Serves Real Workflows

The UI should be designed around actual user workflows.
- The first screen should be a functional experience, not just a landing page.
- Loading, error, and empty states must be clear.
- Forms must be validated reasonably.
- UI should not contain business logic that the backend/core should decide.

### No Implementation Leakage in User-Facing Copy

User-facing copy must describe **what the user can do or observe**, not **how the system is built**. Implementation details (database names, storage engines, internal module names, protocols, versions) must not appear in UI strings, empty states, error messages, tooltips, or onboarding intended for end users.

- ✅ "Your data is saved automatically."
- ❌ "Your data is persisted to the core database."
- ✅ "Credentials are stored securely."
- ❌ "Credentials are stored in the OS keychain, never in SQLite."
- ✅ "No saved commands yet. Create one to get started."
- ❌ "No saved commands yet. They are stored in the core database."

Implementation details belong in:
- Developer docs (`docs/`).
- Diagnostics / About / Debug screens clearly labeled as technical.
- Logs and telemetry (engineering artifacts, see Rule 34).

When a user *needs* to know where something is stored (e.g., for backup, portability, or security decisions), describe it in **user terms**, not system terms:
- ✅ "Credentials are stored on this device only and are not synced."
- ❌ "Credentials are stored in the OS keychain."

### Anti-Pattern: "Technology Bragging" in User-Facing Copy

A common AI failure mode is to narrate the technology it just used inside user-facing strings. This is not helpful disclosure — it is the model leaking its own implementation state into the UI. Treat it as a defect.

Signals that a string is technology-bragging:
- It names a database, cache, queue, framework, library, or protocol (SQLite, Redis, PostgreSQL, FastAPI, Vue, OS keychain, gRPC, ...).
- It names a version number of any of the above.
- It describes where data is stored rather than what the user can do with it.
- It compares two internal implementation choices ("stored in X, never in Y").
- It sounds like a commit message or a README line, not a UI string.

Correct rewrite pattern:
- Replace "how it is built" with "what the user can do or observe."
- Replace storage-engine names with user-meaningful outcomes (e.g., "saved on this device", "synced across devices", "encrypted").
- If the technical detail genuinely matters to the user (backup, portability, security decision), describe it in user terms, not system terms.

Where technology details belong:
- Developer docs (`docs/`).
- Diagnostics / About / Debug screens, clearly labeled as technical.
- Logs and telemetry (engineering artifacts, Rule 34).
- **Never**: empty states, primary UI copy, onboarding, success messages, or actionable error messages.

### User-Facing Copy Checklist

Before committing any user-facing string, verify:
- [ ] Empty state tells the user *what to do next*, not *how the system works*.
- [ ] Error message tells the user *what to do*, not only *what the system failed on*.
- [ ] No table, database, module, protocol, or version names leaked into UI.
- [ ] No comparison between internal implementation choices.
- [ ] The string reads as user language, not as a commit message or README line.

## 19. Discipline for Code Assistants

When using agents or assistants:
- Require them to read the context first.
- Require actual implementation for "do it" tasks.
- Enforce project rules (e.g., no comments).
- Require them to run tests and update documentation/TODOs.

### Agent Negative List

An agent must not:
- Guess business rules when the behavior can be audited.
- Rewrite large code before baseline is locked (Rule 36).
- Change production behavior during refactor without explicit business approval.
- Add runtime dependencies only to run tooling (Rule 31).
- Commit before regression passes.
- Activate a feature / processor / worker before direct regression passes.
- Substitute mocks for real DB when transaction rollback testing is feasible (Rule 12).
- Modify files unrelated to the current slice.
- Leave documentation stale after a feature is complete.
- Create duplicate or versioned docs when a single living document is expected (Rule 35).
- Claim tests passed when they have not run.
- Bypass Git scope audit before commit.
- Continue after a failed precheck (Rule 38).
- "Fix" unexplained data anomalies without proving the cause (Rule 40).
- Leak implementation details into user-facing copy, or narrate the technology used as if it were user value (Rule 18).

## 20. Definition of "Done"

A task is done when:
- The main behavior is functional.
- Critical edge cases are handled.
- Tests/verification have passed.
- Docs/TODOs are updated.
- No unrelated dirty files remain.
- A commit is created for a completed phase.

### Definition of Done by Change Type

Beyond the general DoD, each change type has additional gates:

**Refactor (shared code)**
- [ ] All consumers identified.
- [ ] Contract defined.
- [ ] Adapter / backward compatibility if needed.
- [ ] First consumer migrated.
- [ ] Exact regression on first consumer.
- [ ] Next consumer migrated.
- [ ] Exact regression on each subsequent consumer.
- [ ] Obsolete path removed.
- [ ] Architecture docs updated.

**Migration (docs, schema, data, code)**
- [ ] Snapshot the source.
- [ ] Convert with a deterministic process.
- [ ] Structural audit of target.
- [ ] Semantic cleanup (if any).
- [ ] Build / compile target.
- [ ] Link / reference audit.
- [ ] Baseline preservation verified (Rule 36).
- [ ] Legacy deleted (not kept in parallel).
- [ ] Invariants checked.
- [ ] Staged audit (Rule 15).
- [ ] Commit with meaningful message.

## 21. New Project Checklist

At the start of a new project, create:
- `README.md` and `.env.example`.
- Migration and test setups.
- Coding rules and architecture notes.
- A realistic `TODO` checklist.

## 22. New Feature Checklist

**Before coding**:
- Which layer does this belong to?
- What is the contract/schema?
- Are migrations or config changes needed?
- What test proves it works?

**After coding**:
- Run relevant tests.
- Review diffs.
- Update docs/TODOs and commit cleanly.

## 23. Avoid Hardcoding

Avoid hardcoding values in the source code. Parameters, configurations, URLs, and secret keys must be placed in environment variables or configuration files. Only hardcode when explicitly requested or after seeking permission from the tech lead/director.

## 24. Standardize Pagination

All list API endpoints must use server-side pagination to ensure scalability and prevent performance bottlenecks. Do not return full table dumps for the frontend to paginate.
- **Backend Standard**: Use the unified paginated response format: `{ "data": [...], "total": int, "page": int, "size": int, "pages": int }`.
- **Frontend Standard**: Use `remote` mode on data tables with reactive tracking of `page` and `pageSize`.
- Default page size should be 10 or 20 unless specified otherwise.

## 25. UI Must Adhere to Project Theme

When building or modifying UI, always conform to the project's established **style, theme, and color palette**.
- Reuse existing design tokens, component variants, spacing, typography, and color variables.
- Do not introduce new colors, fonts, shadows, or theme systems that conflict with the project.
- If the project has **no theme yet**, stop and **ask the stakeholder** what theme/style is required. Never invent a style or theme on your own.
- Any proposal for a new theme must be approved and documented before implementation.

## 26. Cross-Module Impact & Integration Sync

Before modifying a module, map its relationships and consumers.
- Identify which modules import, call, or depend on it.
- Determine whether the change can break, degrade, or silently change behavior elsewhere.
- Check all integration surfaces: UI, CLI, API, workers/jobs, schedulers, webhooks, exports, docs, tests.

When deploying a change, **synchronize all related parties**. A change is not complete until every consumer is either updated or verified unaffected. Example: after modifying a module, do not integrate only for the UI and forget the CLI, the API layer, or the worker that also consumes it.

If an impact cannot be resolved within the current slice, document it, open a follow-up item, and inform the stakeholder — do not silently leave consumers broken.

## 27. Docs-Driven Development

Development must be guided by the project's documentation.
- **Stick closely to the docs.** Do not deviate from what has been agreed in architecture notes, plans, contracts, and TODOs.
- **If something is not documented, ask first.** Do not guess, invent scope, or make unilateral decisions on undocumented areas.
- **Before implementation**, ensure the relevant docs, plan, and TODO exist. If they don't, create or request them before writing code.
- **Cover the full scope described in the docs** for the part being worked on. Avoid half-finished work that leaves a documented requirement partially implemented.
- When reality forces a change from the docs, update the docs first (or in the same slice) and get agreement — do not let code and docs drift.

## 28. Pre-Implementation Rule Reflection

Before starting any implementation, **briefly reflect on the entire rule set** in the most concise way possible to avoid wasting tokens.

- Run a quick mental (or written) pre-flight checklist against these rules.
- Identify which rules are most relevant to the current slice (layers, contracts, migrations, config, docs, UI theme, UI copy leakage, cross-module impact, single source of truth, baseline, change classification, script safety, abstraction discipline, debug isolation, source-of-truth hierarchy, fact/inference/assumption, tests, commits, environment isolation, dependency scope, remote-machine handling, no fabrication, language consistency).
- The goal is not to recite every rule, but to **understand and absolutely follow** the ones that apply.

The reflection should be short — a few lines — but it must genuinely shape the implementation, not be a formality.

## 29. One-Line Summary

Develop projects by working in small slices, ensuring clear contracts, minimizing "magic," testing based on risk, locking baselines before refactor, classifying changes before coding, writing fail-safe scripts, refusing premature abstraction, isolating debug variables, following a documented source-of-truth hierarchy, labeling facts vs. inferences vs. assumptions, keeping documentation realistic, and adding complexity only when truly needed — while always respecting the existing theme, keeping user-facing copy free of implementation leakage and technology bragging, syncing every affected module, following the docs before touching code, isolating execution environments, scoping dependencies to the correct project type, interacting with remote machines through an explicit script/output handshake rather than assumptions, never asserting unverified facts as true, enforcing English-only engineering artifacts with explicit i18n handling for user-facing content, and enforcing a single source of truth per technical concern with automated detection and blocking enforcement.

## 30. Isolate Execution Environments by Default

Whenever a script is run or a dependency is installed, **isolate the environment** unless there is a documented reason not to.

- Never install into, or mutate, the system/global Python (or equivalent runtime) on the machine.
- Prefer project-local isolation: `uv`, `venv`, `conda`, `nvm`, containers, etc.
  - Example: use `uv` to install packages into a disposable or project environment instead of `pip install` into the system interpreter.
- One-off, exploratory, or diagnostic scripts are **not** an exception — they must also run in isolation.
- If isolation is genuinely impossible, state why explicitly before proceeding.

## 31. Match Dependency Installation to Project Type

Before adding a library, decide **where** it belongs based on the nature of the project:

- **Research / playground / experimental project**
  - Install freely into the project's own isolated environment.
  - It is acceptable to test and discard dependencies here.

- **Production project**
  - **Testing / temporary evaluation** → install only in a disposable or test-only environment. Do not touch the production runtime.
  - **Supplementary / developer tooling** → keep it in dev/test dependencies.
  - **Only add to production dependencies when the production system actually uses it.**
  - Never add a dependency to a production environment "just in case."

The guiding question: *"Will the production system actually execute this code?"* If the answer is not a clear yes, it does not go into production dependencies.

## 32. Remote Machine Interaction Protocol

When the user refers to a **server or machine other than the one currently running**, treat it as remote by default.

- Do **not** assume you can execute commands there directly.
- Do **not** fabricate remote state, paths, environment, or output.
- Offer the user one of these options:
  1. Provide a **self-contained, idempotent script** (clear inputs, outputs, and side effects) for the user to run on the remote machine, then ask them to return the output for analysis.
  2. Ask whether they prefer to **create the script together and pull it onto the server themselves** before running.
  3. Request the specific **logs, command outputs, or config** needed before drawing any conclusion.
- Remote scripts must follow **Rule 11 (Idempotency and Audit)**, **Rule 30 (Isolate Execution Environments)**, and **Rule 38 (Fail-Safe & Self-Verifying Scripts)**.
- If the remote environment is unknown, ask for it (OS, runtime version, permissions, network access) before writing the script.

## 33. No Fabrication; Verify Before Asserting

Never present unverified information as fact. This applies to code, docs, tests, error messages, commit messages, chat replies, and scripts.

- Do **not** invent: file contents, APIs, function signatures, library behavior, config values, command outputs, logs, test results, remote state, or version numbers.
- If you have not read the file, do not claim what it contains.
- If you have not run the command, do not claim what it outputs.
- If you have not checked the library, do not claim how it behaves.
- Distinguish clearly between **verified**, **assumed**, and **unknown**. Mark assumptions explicitly (e.g., "assuming X; verify with …").
- When something cannot be verified in the current slice, say so and provide the exact step the user can run to verify it.
- When a fact is uncertain, ask or check first — do not fill the gap with a plausible guess.
- Fabricating success (e.g., "tests pass", "deployed", "fixed") without evidence is a critical violation.

### Fact / Inference / Assumption Labeling

Every non-trivial statement in analysis, review, or response must be labeled as one of:

- **Fact** — verified by reading a file, running a command, or querying real data.
- **Inference** — derived logically from facts but not directly verified; must be tested before being treated as fact.
- **Assumption** — believed but unverified; must be stated explicitly and, where possible, verified before action.

Never silently promote an inference to a fact. A chain of reasoning is not evidence.

## 34. English-Only Engineering Language; i18n for User-Facing Content

### Always English (100%, no exception)
The following must be written in English, regardless of the team's or user's spoken language:
- Code identifiers: variables, functions, classes, modules, files, directories.
- Code comments (when justified per Rule 3).
- All documentation: `README`, `docs/`, architecture notes, contracts, ADRs, runbooks, changelogs.
- Commit messages, branch names, PR/MR titles and descriptions.
- `TODO` items.
- Test names and test failure messages.
- Logs, telemetry, and internal error messages.

There is no exception to this list. If any of these appear in another language, treat it as a violation and fix it.

### User-facing content
User-facing strings (UI copy, end-user error messages, onboarding, localized help) may be non-English **only if** the project explicitly serves a single-language user base, and that scope is documented in `README` or architecture notes.

- Default assumption: a project is **not** single-locale unless documented otherwise.
- If non-English user-facing content appears in a project whose locale scope is not documented → **stop and ask the user** whether to introduce i18n before writing more strings.
- Do not unilaterally decide to add, expand, or skip i18n.

### When encountering non-English text
- In an **engineering artifact** (code, comment, doc, commit, log, test) → treat as a violation; fix or propose a fix.
- In **user-facing content** → verify the project's documented locale scope:
  - Single-locale documented → keep it.
  - Not documented, or multi-locale expected → ask the user about i18n before proceeding.

### Agent chat replies
- Reply in the user's language when discussing engineering work.
- When quoting or describing an engineering artifact (code, commit, error, log, path, identifier), keep it in its original English form — do not translate.

### Override
If a project explicitly documents a different working language in `README` or architecture notes, that documented choice overrides this rule. Absent such documentation, this rule applies as written.

## 35. Single Source of Truth for Technical Design

Every technical concern must have exactly one canonical source. No duplicated truths.

### Canonical sources (examples)
- API contract → OpenAPI / GraphQL schema / protobuf.
- Database schema → migrations + models (migrations are authoritative).
- Configuration → `.env.example` + a single typed config loader.
- Shared types → one shared type module per language.
- Constants and enums → one module; never re-declared elsewhere.
- Business rules and permissions → service/domain layer only.
- UI design tokens → one theme/token file (see Rule 25).
- i18n strings → one locale file per locale.
- External integration contracts → versioned spec, not scattered inline strings.

### Rules of application
- **Derive, do not duplicate.** Generated artifacts (clients, types, docs) must be produced from the canonical source, never hand-maintained copies.
- **No parallel definitions.** If two files describe the same thing, one is wrong or redundant — resolve it, do not let both live.
- **Create the source before expanding usage.** If a concern has no canonical source yet, create one before adding a second consumer.
- **Consumers read from the source.** UI, CLI, API, workers, and docs must all derive from the same canonical source; none may redefine it locally.
- **Documented override only.** A deliberate exception must be documented next to the source with the reason and owner; otherwise the source is absolute.

### Detection (must be automated where possible)
Drift must be detectable without relying on someone remembering to look:
- Schema/contract drift tests between producer and consumer.
- Config validation at startup (fail fast, not silently default).
- Lint rules against duplicated constants, hardcoded strings, or re-declared types.
- Type checks against generated types, not hand-written ones.
- CI step that regenerates derived artifacts and fails if `git diff` is non-empty.
- Doc/schema checks that fail when docs drift from the canonical source.

### Prevention (drift must not be allowed to run)
Detection without enforcement is not enough. At least one of these must be in place for every canonical source:
- **CI gate** that fails the build on drift.
- **Pre-commit hook** that regenerates or validates before commit.
- **Startup validation** that refuses to boot with an inconsistent config/schema.
- **Contract test** that fails when producer and consumer disagree.
- **CODEOWNERS** on canonical source files so changes require review.
- **PR checklist item** requiring the author to confirm SSOT impact.

If CI does not exist yet, the minimum acceptable enforcement is startup validation plus a documented manual check script (e.g., `make check-ssot`); CI gating must be tracked as a `TODO` item under Rule 14.

### When legacy drift already exists
Do not silently fix it and do not silently tolerate it:
1. **Document** the drift: where it is, who owns it, blast radius, and the plan to converge.
2. **Add a guardrail** that blocks *new* drift even while old drift remains (e.g., a scoped lint allowlist with an expiry note).
3. **Open a follow-up** `TODO` item per Rule 14, linked to the drift note.
4. If the drift can cause data loss, security issues, or broken consumers, **block deployment of the affected path** until resolved — do not ship on top of a known lie.

### Source of Truth Hierarchy (when sources conflict)

When canonical sources disagree, resolve them in this order — higher overrides lower:

1. **Confirmed production / legacy behavior** (validated with real data, not assumed).
2. **Actual database schema** (queried from the live DB, not from docs).
3. **Real data observed** (queried and verified).
4. **Current code** (what actually runs).
5. **Documentation** (what is written about the system).
6. **Assumption** (what someone believes).

Do not let older documentation override the real DB schema. Do not let an assumption override real data. When the hierarchy is used to override a lower source, update the lower source (typically docs) in the same slice so drift does not persist.

### Capability-Based Sharing, Not Resemblance-Based

When deciding whether logic is "shared," base the decision on **capability**, not on **visual similarity** of two files. Extract to a shared module only when:
- The behavior is genuinely the same (proven by contract and tests).
- The contract is explicit.
- There are **at least two real consumers** (not hypothetical future consumers).
- Regression proves the shared version preserves the behavior of every consumer.

Extracting because two files "look alike" is not sharing — it is premature abstraction (Rule 39).

## 36. Baseline Locking Before Refactor

Before refactoring any important subsystem, **capture an explicit baseline of observable output**:

- Row counts, checksums, distributions, or any metric that characterizes current behavior.
- Store the baseline in the project (e.g., a test fixture or a doc) — not just in the conversation.

After the refactor, the same measurements must **match exactly**. If they differ:

- **Stop immediately.** Do not continue.
- Do not say "looks fine" or "seems the same."
- Determine whether the diff is a bug, an intended behavior change (Rule 37), or a test error (Rule 12), and report the classification.
- Only after classification may the next step proceed.

Baseline is mandatory for: processor pipelines, business rule rewrites, boundary changes, schema migrations with data impact, and any change whose output shape can affect downstream consumers.

## 37. Classify Changes Before Coding

Every change must be classified before implementation begins. The three categories have different verification requirements and must not be mixed in a single commit unless the mixture is unavoidable and justified.

- **Business change** — alters observable behavior (rules, thresholds, outputs).
  - Requires explicit business confirmation.
  - Requires new/updated tests that describe the new behavior.
  - Baseline updates are expected.

- **Refactor** — preserves observable behavior, changes internal structure.
  - Requires exact regression against the locked baseline (Rule 36).
  - Requires that no consumer observes a difference.

- **Boundary / infrastructure change** — moves or redefines a boundary (module split, dependency direction, shared extraction).
  - Requires regression on **every consumer** of the boundary (Rule 26).
  - Requires updated architecture docs.

If a change seems to require more than one category in a single step, split it. Mixing categories hides which behavior changed and why.

## 38. Fail-Safe & Self-Verifying Scripts

Any script that mutates the project (file edits, DB writes, config changes) must be **fail-safe** and **self-verifying**.

### Precheck
Before mutating anything, verify preconditions:
- Correct repository / workspace.
- Expected Git HEAD.
- Clean or expected working tree.
- Target files / tables / state exist (or do not exist, if creation is expected).
- Scope of the change matches what was requested.

If any precheck fails → **stop**. Do not patch and hope.

### Self-verification
After mutation, run the minimum verification that proves the mutation is correct:
- Parse / AST / compile checks.
- Behavior gate (unit or target test).
- Integration gate (where applicable).
- Git scope check (`git diff --check`, staged diff check).

### Restore on failure
If a mutation-script step fails verification, restore the previous state where technically possible, and report:
- What was applied.
- What was restored.
- What was left untouched.
- What the operator must verify manually.

Do not leave the repository in a state the operator did not approve.

## 39. No Premature Abstraction

Do not extract an abstraction just because two pieces of code look similar. Extract only when **all** of these hold:

- The **behavior** is genuinely the same (not just structurally similar).
- The **contract** is explicit and stable.
- There are **at least two real, current consumers** (not hypothetical future ones).
- Regression proves the shared version preserves each consumer's behavior.

If any of these is missing, keep the code separate. Duplication is cheaper than a wrong abstraction; wrong abstractions create compatibility debt that is harder to remove than duplicated code.

When in doubt, wait for the third consumer. Rule 35 prevents duplicate *truths*; this rule prevents premature *shared machinery*. They are complementary, not contradictory.

## 40. Debug Isolation (One Variable at a Time)

When debugging an unexplained behavior:

1. **Isolate the variable.** Change one thing at a time.
2. **State a hypothesis.** What do you believe is causing it, and why?
3. **Prove or disprove** the hypothesis with a specific test, query, or audit.
4. **Only after proof**, change production code.

Do not, in the same step:
- Rename modules.
- Move files.
- Introduce a new abstraction.
- Refactor a pipeline.
- *and* fix the suspected bug.

If the change set mixes debug-fixes with structural changes, you cannot tell which change fixed (or caused) the behavior. When debugging, keep the diff minimal and reversible.

If the behavior is genuinely an anomaly with no clear explanation, **do not "fix" it by forcing it to a plausible value**. Prove the source of the anomaly first (see Rule 33 on facts vs. inferences). A fix for an unexplained symptom often destroys an intentional legacy behavior.

## 41. Generic Migration Protocol

Any migration — documentation, schema, data, code, infrastructure — follows the same shape:

1. **Snapshot** the source. Preserve the ability to compare before/after.
2. **Convert** with a deterministic, reproducible process (a script, not hand edits).
3. **Structural audit** of the target (shape, references, completeness).
4. **Semantic cleanup** — normalize naming, remove leftover artifacts from the source format.
5. **Build / compile / validate** the target in a real environment.
6. **Link / reference audit** — every reference resolves.
7. **Baseline preservation** — the target preserves the observable meaning of the source (see Rule 36).
8. **Delete the legacy source** — do not keep both indefinitely.
9. **Invariant check** — the SSOT rule (Rule 35) still holds; no duplicated truth.
10. **Staged audit** — `git diff --check`, staged-scope review.
11. **Commit** with a meaningful message and a checkpoint note.

Deviations from this protocol must be documented with reason and owner. Silent deviations become migration debt.
<!-- deepflow-skills:general-development-rules@1.0.1:end -->
