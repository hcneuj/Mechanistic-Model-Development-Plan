# RUN PLAN — `<domain from §1>`

> **The inner plan** (see §2 of `Mechanistic_Model_Development_Plan.md`). The phases of the outer
> plan say *what the procedure is*; this file says *what we are modeling, where we are in it, and
> what is left*.
>
> Rewritten by Claude Code at every node transition. **First file read whenever a session
> resumes** — Block 1 alone must be enough to restore the run's framing without re-reading the
> data or re-running inference.
>
> **Scaffolding note.** This template is static, dataset-independent, and never edited per run.
> Phase 0 copies it to `RUN_PLAN.md` and fills it in. Placeholders are written `<like this>`.

---

## Preamble — how to maintain this file

### Format rules

| # | Rule | Why |
|---|---|---|
| 1 | **Four levels is the expected shape, not a ceiling**: root → phase → state-equation *or* refinement pass → term → primitive action. Do not flatten below them; a fifth level is permitted where the work genuinely needs one. | Shallow decomposition fails badly on long-horizon work. Level 4 is already a single tool call, so that is normally the floor — but the number describes the work, it is not a budget. Use rule 3, not a shallower tree, to keep the file small. |
| 2 | **`think:` ≤ ~120 words**, carried only on the active node and its ancestors | A completed node's reasoning belongs in the audit log |
| 3 | **Collapse on completion**: a finished subtree becomes one line — title, `domain:` line, one-clause outcome, audit pointer. **Never applies to Block 1.** | This is what bounds the file |
| 4 | **Observations are pointers** to artifact files, never inlined values | Keeps the file flat and keeps dataset values out of it |
| 5 | **Node tags `{#id}` are never reused or renumbered** | Keeps `plan_node` cross-links in the audit log valid for the life of the run |
| 6 | **One file** — no per-phase or per-pass copies | History lives in the audit log |
| 7 | **Domain anchoring — every node, every step**: a one-clause `domain:` line naming what the node does *in the declared domain's terms*, written on open and re-checked on close. **Survives collapse.** | Availability is not enforcement — the framing must be *applied* at each step, not merely readable at the top of the file |
| 8 | **Block 1 is amended, never overwritten** | A run must be able to show what it originally believed and when that changed |

**Rule 7 is the one most easily faked.** A `domain:` line must name the process as it occurs in
the mechanism §1A declares. *"Second-order interaction between two states"* is a dynamical
description and does **not** satisfy it. If the node cannot be stated as a mechanism in this
domain, that is a finding — the work is misconceived or the term does not belong.

Status markers: `[ ]` queued · `[~]` in progress · `[x]` complete · `[!]` failed, awaiting a
parent decision.

### Transition protocol

Each row is a situation and the edit it requires. Every transition rewrites this file.

| Situation | What to write |
|---|---|
| **Every transition, without exception** | Re-read Block 1 in full. Confirm Block 3's domain line still matches §A. Any node touched gets its `domain:` line written or re-checked (rule 7). |
| **Open a phase** | Emit **every** sibling subtask at once, ordered (at Phase 2: driver states first, from the signature report). Write the phase node's `think:` — the ordering rationale — and its `domain:` line. Then start only the head. |
| **Descend into a node** | Set it `[~]`; write its `domain:` line, its `think:`, and its full child list before doing any of the work. |
| **A child completes** | Re-check its `domain:` line against Block 1 §A/§B — if the justification reads generically, the node is **not** done. Then collapse it to one line keeping the `domain:` line, outcome and audit pointer. Refresh the parent's `think:` and **refine the parent's remaining subtasks** in light of what the child established. Update Blocks 3 and 4. |
| **A child fails** (`[!]`) | Record the failing signal on the node in one clause. Return to the parent and refine: alternate mechanism, alternate coupling, **alternate functional form**, or prune. Do not retry unchanged. |
| **All children done** | Before marking the parent `[x]`, re-check the invariant status in Block 1 §E. If an invariant is not yet met, the parent is **not** done — queue the work that would meet it. |
| **No children left but the goal is unmet** | Queue further subtasks rather than declaring completion. (E.g. a pass ends with residuals still structured above the noise floor.) |
| **An undeclared unobserved state looks necessary** | **Stop. Do not add it.** Set the node `[!]`, and put it to the user with all five: what the state represents in the mechanism · which Phase-1 signatures the observed states cannot explain without it · supporting evidence where it exists, otherwise the kinetics plus reasoning, labelled · what it would couple to (no-sink) · what the model will fail to reproduce if declined. Record the outcome in Block 1 §B and §C. If declined, log the limitation and continue without it. |
| **Root context changes** | Append an amendment to Block 1 §C naming the pass that made it. Leave the original standing. Re-check every admitted term whose justification depended on what changed. |
| **Session resumes** | Read this file top to bottom before anything else. Block 1 restores the framing and the rules, Block 2 the queued work, Block 3 the position and the domain, Block 4 what was last seen. |

### Backtracking triggers

All are signals the protocol already produces — none is a judgment call.

| Signal | Node effect | Then |
|---|---|---|
| A proposed term **contradicts** the established behaviour of the variables involved | `[!]` | parent refines: correct the direction, or choose a different mechanism. **Absence of a reference is never this signal** — an unprecedented term is admitted on kinetics plus rationale |
| A justification is generic, or contradicts the domain knowledge, constraints or latent-state assessment in Block 1 | `[!]` | rewrite it in the domain's terms, or reject the term — a term that cannot be stated as a mechanism in this domain has no usable rationale |
| Connectivity check reports a state with no outgoing coupling | `[!]` | **automatic** no-sink closure — no user approval — **provided the coupling routes to a state already in the system**; recorded as a *forced refinement* |
| No coupling among the existing states can close the sink; only a **new unobserved state** would | `[!]` | **the automatic path stops here.** Unless the state was declared in §1A, put it to the user with the five-part evidence and wait — never added on the agent's own authority |
| A fit completes | `[x]` | re-inject parent plan with per-state RMSLE against the replicate-SD noise floor, **and the list of Phase-1 signatures the system still fails to reproduce** |
| RMSLE regresses against the incumbent | `[!]` | the mechanism just encoded, or the state it was routed into, is wrong — return to the kinetics and the variables' behaviour, and to the literature where it exists, and re-diagnose. Do **not** try a different term merely to move the score. **An unreproduced Phase-1 kinetic signature *is* a licensed reason to revisit a term's functional form** — cost says nothing about which form is right; a mismatched shape does |
| A Phase-1 kinetic signature is still not reproduced (peak, plateau, lag, damping, equilibrium) | stays `[~]` | name the unreproduced signature and the state it belongs to, then ask whether the process is **absent or mis-shaped**: if no term covers it, determine what mechanism produces it in this domain — from the kinetics and the variables' behaviour, with evidence where it exists — and queue that mechanism; **if a term already covers it, queue a replacement of that term's form** |

---

# BLOCK 1 — Root context & invariants

> Re-read in full at **every** transition. Never collapsed, never summarized, only amended.
> This is the record every term is justified against, from the first equation to the last
> refinement pass.

## A. Run context from §1A — user-provided

| Field | Value |
|---|---|
| Domain / mechanism being modeled | `<verbatim from §1>` |
| Known / assumed mechanisms, conservation laws, constraints to honor | `<verbatim, or "none supplied">` |
| Unit overrides | `<verbatim, or "none — inferred">` |
| Note on data layout | `<verbatim, or "none">` |
| **Unobserved states declared by the user** | `<named list — carried as given, no approval needed>` **or** `"none — forbidden by the user"` **or** `"blank — none declared"`. Determines the gate below. |
| **Parameter search scale** | `<default — decided per parameter by Claude Code from the kinetics, the observed scales, and reported values where they exist; log10 and linear may be mixed, each justified and logged>` **or** `<the user's override — "all log10" / "all linear" / the named parameters fixed — and why>`. The per-parameter scales themselves live in the audit log, not here. |
| **Error scale (RMSLE)** | `<default — log10 for every state>` **or** `<the user's override, per state, and why>` |
| **CPU cores for fitting** | `<user value from §1A>` **or** `<default — half of N available = M>`. Execution setting, not a modelling premise; recorded so run timings stay interpretable. |

## B. Run context from §1B — inferred in Phase 0

| Field | Value |
|---|---|
| Data file(s) & the columns pulled from each | `<file list; per state, the time column and the value column pulled from it, in ODE state order — no merge, no combined frame>` |
| Time variable | `<column>` `<units>` |
| State variables | `<columns, in the order they will be encoded>` |
| Observed states | `<subset>` |
| Latent-state assessment | One of: `declared by the user — carried as given` · `not required — the observed states account for the dynamics` · `undeclared but apparently required — PROPOSAL, awaiting the user`. Revisited in Phases 2/5. **A proposal is never a decision.** |
| Replicate structure | `<replicates per timepoint; any timepoints that differ>` |
| Units / scales | `<per state, as inferred>` |
| Detection limits / floors | `<any assay floor or clipping applied, and to which state>` |

## C. Amendments

> Appended when the root context legitimately changes — a revised §1, or a latent-state
> assessment updated in Phase 2/5. The original entry above stays as written.

| Pass | Field amended | Change | Why |
|---|---|---|---|
| `<n>` | `<field>` | `<from → to>` | `<reason, with the evidence that forced it>` |

## D. Invariants — re-read on every transition

- **ONE model**, grown term by term. No candidate-model enumeration. **No AIC/BIC.**
- **Two admission gates**, both required, both checked against §A/§B above: (1) a Phase-1 data
  signature, (2) the fully-connected / no-sink rule. Every admitted term additionally **records**
  a mechanistic/domain rationale **stated in this domain's terms** plus a neutral provenance
  note — a record for the user's judgement, **not a third gate**.
- **Kinetics choose the form** — which variables interact comes from the mechanism; the
  functional form comes from the Phase-1 signature, **never from what is citable**.
- **Refused only when contradicted** — a term no reference supports is admissible; a term that
  contradicts the established behaviour of its variables is not.
- **Domain anchoring** — every node carries a `domain:` line (rule 7); no node closes on a
  generic justification.
- **Fully connected, no sinks** — every state has ≥ 1 incoming *and* ≥ 1 outgoing coupling into
  another equation. **Topological, not mass-conserving**; efficiency and metabolic losses may be
  non-conserved. Close an apparent sink by determining the genuine coupling from the kinetics and the
  variables' known behaviour, routing it to a state **already present** — *that* a sink must be
  closed is structural, never a literature question. A new state **only** as a genuine hidden driver,
  never as a bookkeeping pool.
- **Best fit** — the finalized model is always the converged parameterization of its structure.
- **`ODE_SYSTEM.py` is regenerated before every refit**, so the file on disk is always what is fit.
- Phases 0–4 run autonomously; **Phase 5 is user-gated**, except the two auto-enforced invariants
  (no sinks, best fit).

## E. Invariant status — as of `<phase / pass>`

| Invariant | Status |
|---|---|
| Connectivity | `<m>/<n>` states have an outgoing coupling · **open sinks:** `<list, or none>` |
| Evidence provenance | `<t>` terms recorded · published work on the variables: `<p>` · prior model: `<m>` · reasoned directly: `<r>`. A neutral tally, **not a completeness check** |
| Rationale recorded | `<c>/<t>` admitted terms carry a rationale · **missing:** `<node tags, or none>`. A rationale is **required**; only its supporting evidence is supplemental |
| Domain anchoring | `<a>/<n>` nodes carry a non-generic `domain:` line · **unanchored:** `<node tags, or none>` |
| Best fit | `<converged | pending | n/a>` |
| Bounds outside reported ranges | `<count, or none>` · flagged in `summary.md` with the range each exceeds |
| Latent states in the model | `<none>` or, per state: `<name — user_declared | user_approved (pass n) | PROPOSED, awaiting user>`. Nothing may sit in the model as `PROPOSED`. |
| Declined latent proposals | `<none | name + the behaviour the model consequently does not reproduce>` |
| Constraints from §A honored | `<yes | which one is at risk, and where>` |

---

# BLOCK 2 — Tree

Every node carries a `domain:` line. It is written when the node opens, re-checked before it
closes, and **kept when the node collapses**.

- [~] {#root} Build one justified ODE model for `<domain>`
        `domain: <the mechanism as a whole, in one clause>`
  - [ ] {#0} **Phase 0** — input contract & framing
  - [ ] {#1} **Phase 1** — diagnostics & signature report
  - [ ] {#2} **Phase 2** — build the model term by term
        `domain: <which part of the mechanism this phase is assembling>`
        `think: <ordering rationale — which states lead, which depend, from the signature report>`
    - [ ] {#2.1} Build the equation for `<state>`
          `domain: <what this state IS in the mechanism, and what acts on it>`
    - [ ] {#2.2} Build the equation for `<state>`
    - [ ] {#2.n} Build the equation for `<state>`
  - [ ] {#3} **Phase 3** — encode → `ODE_SYSTEM.py` + metadata
  - [ ] {#4} **Phase 4** — first fit (`n_boot=0`)
  - [ ] {#5} **Phase 5** — refinement (user-gated; one diagnosis per pass)
  - [ ] {#6} **Phase 6** — validation & reporting

> **Expansion shape.** A state-equation node expands into one child per term; a refinement-pass
> node expands into the edits that one diagnosis entails. A completed node collapses —
> but keeps its `domain:` line, so the finished tree still reads as an account of the mechanism:
>
> ```
> - [x] {#2.1} Build the equation for <state> — 3 terms admitted, gives <state> an
>       out-edge into <state> → audit terms[0..2]
>       domain: <what this state is in the mechanism, and what acts on it>
> ```
>
> An in-progress node keeps its reasoning and children visible:
>
> ```
> - [~] {#2.2} Build the equation for <state>
>       domain: <what this state is in the mechanism, and what acts on it>
>       think: <≤120 words — the signature motivating these terms, which already-present
>       states are candidate couplings, which open sink this equation is expected to close>
>   - [x] {#2.2.1} term <symbolic form> — admitted, rationale recorded
>         domain: <the process this term represents in the mechanism — not its algebraic form>
>   - [~] {#2.2.2} term <symbolic form> — evidence search in progress
>   - [ ] {#2.2.3} term <symbolic form> — turnover
> ```

---

# BLOCK 3 — Current position

- **Domain:** `<the mechanism being modeled, restated in one line>`
- **Node:** `{#<id>}`
- **Path:** `<root → phase → node>`
- **Last transition:** `<descend into #id | return from #id (complete) | return from #id (failed: reason)>`
- **Next action:** `<the single next thing to do — stated so a resumed session need not infer it>`

> The domain is repeated here on purpose. It must never be possible to read *where we are*
> without also reading *what we are modeling*.

---

# BLOCK 4 — Observations (last 3, pointers only)

- `<path/to/artifact>`
- `<path/to/artifact>`
- `<path/to/artifact>`
