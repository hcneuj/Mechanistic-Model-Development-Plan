# Mechanistic Model Development Plan

> Working document / template — read, edit, and **fill in the §1 domain field** (plus any
> optional §1 fields); Claude Code infers everything else directly from the data files.
>
> **Goal:** a *general, reusable protocol* (methodology + data-agnostic scaffolding code)
> that directs Claude Code to develop **one** mechanistic ODE model **from scratch for any
> time-series dataset from any natural or physical mechanism**. The model is fit with the
> existing inference engine in `odeBLP_MAIN.py`.
>
> **Core principle:** the protocol builds a **single** model, growing it term by term. Every
> term in the system of equations must carry an explicit **mechanistic justification** rooted
> in the domain (e.g., for a biological mechanism, a biologically motivated reason; for a
> chemical mechanism, a kinetic reason; etc.), *and* backed by a signature in the data. The
> **kinetics drive the model**: which variables interact, and in which direction, comes from the
> mechanism, while the **functional form is chosen from the data's signature — never from what
> happens to be citable**. Supporting evidence about the variables is **supplemental**: Claude
> Code searches for it, records what it finds, and records a short neutral note of where the
> reasoning came from — including that Claude Code reasoned it directly. **A term is never
> refused for lacking a reference**; it is refused only when it contradicts the established
> behaviour of the variables involved.
> The protocol does **not** enumerate many competing candidate models, and does **not** use
> AIC/BIC.
>
> **Objective — reproduce the kinetics; the loss follows.** The goal is a system whose
> dynamics *are* the dynamics in the data: the same rises, peaks, plateaus, lags,
> oscillations, damping and approaches to equilibrium, **in every state at once**. The RMSLE
> cost is the instrument that fits parameters and the diagnostic that localises where the
> kinetics do not yet match — it is **not** the quantity the modeller optimises. A system
> that reproduces the kinetics across all variables minimises the cost *as a consequence*.
> This is why the protocol fits **all** the data and never withholds any of it, and why terms
> are never selected or discarded by whether they move a score: a term is included because
> the kinetics and what is known about the variables say the mechanism is there, and for no
> other reason.
>
> **Structural constraint — fully connected, no sinks (a connectivity property):** the system
> of ODEs must be **fully connected** (every state is coupled into one system; no isolated
> equation) and must contain **no sinks**. "No sink" is a **topological property, not a
> mass-conservation one**: every equation must have at least one **input** (an incoming
> coupling) **and** at least one **output** that feeds another equation, so the whole system is
> connected and no single equation is a terminal node with no downstream effect. This does
> **not** require that every efflux be conserved as an influx elsewhere — conversion-efficiency
> and metabolic losses may be non-conserved. When a state appears to have no output into
> another equation, the fix is **not** to invent a bookkeeping pool: **Claude Code determines the
> genuine mechanistic coupling** that gives that variable an output into the rest of the system
> — from the kinetics and from what is known about the variables involved, with any supporting
> evidence recorded as supplemental — and encodes that coupling, using the states already
> present. Introducing a **new / unobserved state is a last resort**, permitted **only** when
> the data, with supporting evidence where it exists, indicate a true hidden driver the
> observed states cannot explain —
> **never** merely to absorb an apparent loss. Closure is therefore achieved whenever the
> observed states can be arranged so that each one both receives from and feeds another equation,
> forming a connected system with no terminal node and, where the data allow, no unobserved
> variables. This constraint is enforced at every term-admission and refinement step.

---

## 1. Dataset specification

Only the **domain/mechanism** is required from the user; a few other inputs are optional.
**Everything structural is inferred by Claude Code from the data files** already sitting in
the working folder.

**A. User-provided**

| Field | Required? | Your value |
|---|---|---|
| Domain / mechanism being modeled | **Required** | `[e.g., influenza infection within a host]` |
| Known / assumed mechanisms or domain knowledge | Optional | `[prior structure, conservation laws, or constraints to honor — leave blank if none]` |
| Units for the time / state variables | Optional (else inferred) | `[specify only to override Claude Code's inference]` |
| Note on data layout | Optional | `[e.g., "variable B is in a separate file" — otherwise Claude Code discovers the files itself]` |
| **Unobserved (latent) variables to include** | Optional | `[name any state the model should carry that the data does not measure — e.g. an intermediate or precursor compartment the domain's standard models include; write "none" to forbid them; leave blank to let Claude Code raise the question if the data and the evidence demand it]` |
| **Parameter search scale** | Optional | `[scale for the parameter search bounds/transforms — leave blank for the default, **Claude Code's per-parameter judgement** from the kinetics, the observed scales, and reported values where they exist (`log10` for some parameters, `linear` for others, each justified and logged). Write "all log10" or "all linear" to force one scale on every parameter, or name individual parameters to fix only those and leave the rest to Claude Code]` |
| **Error scale (RMSLE)** | Optional | `[scale for the per-state error — leave blank for the default, **`log10` for every state**; name the states to change only if you want to override it]` |
| **CPU cores to use for fitting** | Optional | `[how many cores the differential-evolution fit may use — leave blank for the default, **half** the cores available on this machine]` |

**B. Inferred by Claude Code from the data (Phase 0) — the user does NOT specify these**

- **Data file(s):** located in the working folder; if state variables are split across
  **multiple files**, each is read as its own dataframe and pulled separately, the per-state time
  and value arrays appended in ODE state order — never merged into a combined frame (§5, Phase 0).
- **Time variable and state variables:** read from the columns.
- **Observed vs. unobserved states:** read directly from what is present in the data.
  **Additionally, Claude Code assesses whether an unobserved (latent) state is mechanistically
  necessary** to explain the system — flagging a **genuine hidden driver** the observed states
  cannot reproduce, *even if the user did not list or anticipate one*. A latent state means a
  real unobserved driver, **not** a bookkeeping pool added to absorb an apparent loss; the
  latter is never a reason to introduce a state (see the no-sink connectivity constraint above).
- **Replicate structure:** detected from repeated time values (no user input needed).
- **Units/scales:** inferred from the data unless the user overrode them above.

> **On unobserved states — who decides.** Which states are *observed* is read from the
> data. Which **unobserved** states the model carries is a **user decision**, in one of three
> ways:
>
> 1. **The user declares them in §1A.** They are part of the model from Phase 2 onward,
>    treated as given — no approval needed and no last-resort test applied, because the
>    user has already made the call. Many domains have standard latent compartments that are
>    routinely modelled without ever being measured; naming them here is the normal case.
> 2. **The user leaves the field blank.** Claude Code may still conclude from the kinetics
>    and the data, with supporting evidence where it exists, that a genuine hidden driver is
>    required — but it **must stop and ask
>    before adding it**, presenting the evidence (§5, Phase 0 / Phase 2 / Phase 5) so the
>    user can decide on an informed basis. It is never added silently.
> 3. **The user writes "none".** The same gate applies and the bar is at its highest: a
>    latent state is proposed only as a **last resort**, after the observed states have been
>    shown incapable of accounting for the dynamics. The user may still decline, in which
>    case the limitation is recorded rather than modelled around.
>
> In all three cases the rule from the header stands: a latent state means a **real
> unobserved driver**, never a bookkeeping pool to absorb an apparent loss.

> Everything below is dataset-independent: the scaffolding reads these inferred facts (plus
> the user's domain input) at run time.

---

## 2. Run context & the two-level plan

§1 establishes the **run context**: the domain the data comes from, whatever domain knowledge
the user supplied, and — once Phase 0 has read the data — the time variable, the state
variables, which states are observed, whether a latent state is mechanistically necessary, the
replicate structure and the scales. Phase 0 says this record *"bounds every later term choice."*
It has to still be bounding them however many refinement passes in, in a different session, after
the conversation that produced it is long gone.

That is what this section is for. Everything in §5 — Phases 0–6 — is the **outer
plan**: static, identical on every dataset, never edited during a run. This section adds the
**inner plan**: a single living markdown file, **`RUN_PLAN.md`**, that carries the run context
forward and records where the run currently is, what remains to be done, and why. Claude Code
rewrites it at every step, and it is the **first file read whenever a session resumes**.

The inner plan is **markdown — not code, and not JSON**. Its only consumer is Claude Code
itself, so it needs no module, no renderer and no schema validation; the discipline lives entirely
in the format rules of §2.3. This keeps the split clean: the cumulative JSON audit log
(§6) is machine-checked and records **what was decided**; `RUN_PLAN.md` is agent-maintained
and records **what the run is working from, what is left to do, and why**. They cross-link through
the node tag; neither absorbs the other.

| | Outer plan | Inner plan |
|---|---|---|
| File | this document + `MECHANISTIC_MODELING_PROTOCOL.md` | `RUN_PLAN.md` (from `RUN_PLAN_TEMPLATE.md`) |
| Lifetime | static; identical on every dataset | live; rewritten continuously during one run |
| Written by | the author of the protocol | Claude Code, during the run |
| Content | phases, decision rules, invariants | run context, position, queued work, and the reasoning behind it |
| Role | *what the procedure is* | *what we are modeling, where we are, and what is left* |

> **Why this is needed.** Phase 2 grows the system one term at a time and Phase 5 is a user-gated
> loop with no fixed number of passes, so a run on a system of any size spans several sessions and
> will cross at least one context compaction. The audit log preserves every decision already
> taken, but on its own it preserves neither the **framing** the run started from nor the
> **forward** half — the queued work, the reasoning that produced it, and the point the run is
> parked at. Without those, a resumed session re-derives its own premises by inference, which is
> how a long run drifts off its own protocol: the admission gates loosen, a proposed term is
> forgotten, an open sink stops being tracked, or a term is justified against a domain framing
> subtly different from the one §1 set. `RUN_PLAN.md` holds both halves on disk rather than in
> context.

### 2.1 The root context — what §1 hands to the run

The first block of `RUN_PLAN.md` is the **root context record**, and it is the reason the inner
plan is introduced here rather than alongside the phases. It is written at the end of Phase 0 and
carries, **verbatim rather than summarized**:

- **From §1A (user-provided)** — the domain/mechanism; any known or assumed mechanisms,
  conservation laws or constraints to honor; any unit overrides; any note on data layout; **the
  unobserved states the user declared, if any** (named, "none", or blank — this is what sets the
  latent-state gate); and
  any **scale overrides** — whether the user forced a parameter search scale or left it to
  Claude Code's per-parameter judgement, and any error-scale override — since a later pass must
  know whether a scale was the user's decision or the agent's. The **CPU-core setting** is
  recorded here too — an execution setting rather than a modelling premise, kept so run timings
  stay interpretable.
- **From §1B (inferred in Phase 0)** — the data file(s) and the time/value columns pulled from each, in state order; the time
  variable; the state variables; which states are **observed**; the explicit **assessment of
  whether a latent state is mechanistically necessary**, including a hidden driver the user did
  not anticipate; the **replicate structure**; the inferred units/scales; and **any detection
  limit or assay floor applied, and to which state** — the field Phase 3 writes to when a state
  carrying zeros or sub-detection values must be put on the log error scale.

Three rules govern it:

1. **It is never collapsed.** The collapse-on-completion rule (§2.3, rule 3) applies to the
   work tree, **not** to this block. The root context is re-read in full at every transition.
2. **It is amended, never overwritten.** Some of it legitimately changes — Phase 0's latent
   assessment is explicitly *"revisited in Phases 2/5"*, and the user may revise §1. When it
   does, the change is appended as a dated amendment naming the pass that made it, with the
   original left standing. A run must be able to show what it originally believed and when that
   belief changed.
3. **It is what terms are justified against.** The two admission gates in Phase 2 — together
   with the rationale and provenance recorded for every term — are checked against *this* record — so a term proposed at a late refinement pass is tested against the same domain
   framing, the same declared constraints and the same latent-state assessment as a term proposed
   in Phase 2. This is the specific consistency the inner plan exists to guarantee.
4. **It is carried at every step, not merely available.** A record that is present but unused
   still permits drift — the framing has to be *applied*, not just readable. Every node in
   the tree therefore carries a **`domain:` line** (§2.3, rule 7) stating, in the declared
   domain's own terms, what that node is doing and to what part of the mechanism it belongs;
   and no node may be closed while its justification is phrased generically rather than in the
   vocabulary of §A. The domain is restated on the way down and re-checked on the way up, so
   it is renewed at every transition rather than consulted once at the start.

> **Consequence for resuming.** A session that has read `RUN_PLAN.md` and nothing else can state
> the domain, the constraints it must honor, which states are observed and which are latent, the
> current invariant status, the active node and the next action — without re-reading the data,
> re-running inference, or re-deriving intent from the accumulated artifacts. That is the
> acceptance test for this block (§8).

### 2.2 The file

`RUN_PLAN.md` has four blocks in this fixed order (see `RUN_PLAN_TEMPLATE.md` for the skeleton).

**Block 1 — Root context & invariants.** The §2.1 record above, followed by the standing
invariants restated in full and their **current status** — open sinks, terms lacking a recorded
rationale, unanchored nodes, best-fit state, bounds searched outside reported ranges, and the
latent-state and §1A-constraint status. The invariants' static text is rewritten only when §1 changes; the status lines are
refreshed at each check.

**Block 2 — Tree.** A nested markdown checklist. Indentation is depth, the checkbox is the node
state, and `{#id}` is a stable node tag. The snapshot below is deliberately taken **mid-run**, so
that all the node states appear at once — `{#2.1}` has finished and collapsed, `{#2.2}` is the
node being worked, and `{#2.3}`/`{#2.4}` were emitted up front by plan-ahead (§2.4) but not yet
opened:

```
- [x] {#2}   Phase 2 — build the model term by term
      domain: <which part of the mechanism this phase assembles>
  - [x] {#2.1} Build the equation for <x_a> — 3 terms admitted, gives <x_a> an out-edge → audit terms[0..2]
        domain: <what x_a is in the mechanism, and what acts on it>
  - [~] {#2.2} Build the equation for <x_b>
        domain: <what x_b is in the mechanism, and what acts on it>
        think: <≤120 words — the Phase-1 signature motivating these terms, which
        already-present states are candidate couplings, and which open sink this
        equation is expected to close>
    - [x] {#2.2.1} term <symbolic form> — admitted, rationale recorded
          domain: <the process this term represents — not its algebraic form>
    - [~] {#2.2.2} term <symbolic form> — evidence search in progress
    - [ ] {#2.2.3} term <symbolic form> — turnover
  - [ ] {#2.3} Build the equation for <x_c>
  - [ ] {#2.4} Build the equation for <x_d>
```

Status markers: `[ ]` queued · `[~]` in progress · `[x]` complete · `[!]` failed, awaiting a
parent decision.

Three rules are visible in that snapshot, and it is worth reading them off it:

- **Collapse (§2.3, rule 3).** `{#2.1}` once had term-children exactly like the ones `{#2.2}`
  shows now; on completion they were replaced by a single line carrying the outcome
  (*3 terms admitted*), the coupling it established, and a pointer to where the detail went
  (*audit terms[0..2]*). `{#2.2}` will collapse to a line of the same shape. This is why the file
  does not grow with the work.
- **`think:` is transient (rule 2).** It sits on `{#2.2}` because that is the active node, and is
  absent from its finished sibling — a completed node's reasoning belongs in the audit log.
- **`domain:` is permanent (rule 7).** Every node carries one, and **`{#2.1}` keeps its own even
  after collapsing.** That is the difference between the two annotations: the reasoning is
  discarded once its work is done, the domain anchor never is, so the finished tree still reads
  as an account of the mechanism rather than a list of edits.

**Block 3 — Current position.** The **domain restated in one line**, then the active node
tag, the root-to-node path, the last transition (descend / return-complete / return-failed),
and the single next action. The domain line is repeated here deliberately: the position block
is what a resuming session reads to orient itself, and it must never be possible to read
*where we are* without also reading *what we are modeling*.

**Block 4 — Observations.** The last **K = 3** observations, recorded as **paths to artifact
files, never as inlined values** — the signature report, a residual-diagnostics table, a
parameter table. This keeps the file flat as passes accumulate, and keeps dataset values out of
the inner plan.

### 2.3 Format rules

1. **Four levels is the expected shape, not a ceiling** — root → phase → state-equation or
   refinement pass → term → primitive action (an evidence search, a model-spec edit, a fit
   invocation). Level 4 is already a single tool call, so that is normally where the work
   bottoms out. **Do not flatten below these levels to save space** (§2.6); rule 3 is how
   space is saved. If a node genuinely needs a fifth level — a term admission requiring
   several distinct evidence searches, or an apparent sink whose destination requires
   weighing several candidate states — **that is permitted**, and is a signal the work is
   more complex than usual rather than a rule violation.
2. **`think:` is capped at ~120 words** and is carried only on the active node and its ancestors.
   A completed node's reasoning belongs in the audit log, not here.
3. **Collapse on completion.** When a node completes, its entire subtree is replaced by a single
   line: the title, a one-clause outcome, and a pointer into the audit log. This is the rule that
   bounds the file. **It does not apply to Block 1** (§2.1).
4. **Observations are pointers**, never values.
5. **Node tags are stable.** Once assigned, a tag is never reused or renumbered, so the
   `plan_node` cross-references in the audit log (§6) stay valid for the life of the run.
6. **One file.** No per-phase or per-pass copies; history lives in the audit log.
7. **Domain anchoring — every node, every step.** Each node carries a one-clause `domain:`
   line naming what it is doing **in the declared domain's terms**, written when the node
   opens and re-checked before it closes. It is not optional and not satisfiable generically:
   *"second-order interaction between two states"* is a dynamical description, not a domain
   anchor; the anchor names the process as it occurs in the mechanism §1A declares. Unlike
   `think:` (rule 2), the `domain:` line **survives collapse** — a completed node keeps it,
   so the tree reads as an account of the mechanism rather than a list of edits.

### 2.4 How the three recursive mechanisms follow from the format

**Plan-ahead decomposition.** On entering a phase, emit **every** sibling subtask at once, then
work only the head, then refine the remainder on return (Phase 2 in §5 states this concretely).
Committing the full list to disk before starting is what prevents the myopic drift of deciding the
next step only ever from the current one.

**Structured re-injection.** Reading `RUN_PLAN.md` at a node transition **is** the re-injection.
Because completed siblings are collapsed to one line each (§2.3, rule 3), the parent's
unfinished subtasks are literally the unchecked boxes adjacent to the current node — the
remaining plan is structurally impossible to lose. And because Block 1 sits at the top of the same
file, every read also re-injects the root context and the invariants, so the framing and the
standing rules are refreshed on the same cadence as the work itself rather than on a call counter.

**Bounded context.** The collapse rule is the sliding window. A completed subtree of any size
becomes one line, so the file's size tracks the depth of the active path and the number of
*queued* siblings — not the number of steps already taken. It therefore reads the same at the
first fit as at any later pass, however many the user runs. **Phase 5 has no pass limit** (§5),
and the collapse rule is why it needs none: each finished pass collapses to one line, so an
unbounded number of passes still yields a bounded plan file. Capping passes to keep the file
short would trade away the work to shorten notes that are already flat.

### 2.5 Backtracking triggers

Every trigger is a **signal the protocol already produces**, not a judgment call — the
invariants of §3 and the diagnostics of Phases 4–5 are what drive the tree:

| Signal | Node effect | Then |
|---|---|---|
| A proposed term **contradicts** the established behaviour of the variables involved | `[!]` | parent refines: correct the direction of the interaction, or choose a different mechanism. **Absence of a supporting reference is never this signal** — an unprecedented term is admitted on kinetics plus rationale |
| The connectivity check reports a state with no outgoing coupling | `[!]` | **automatic** no-sink closure (Phase-5 invariant 1, no approval needed), recorded as a forced refinement |
| No coupling among the existing states can close the sink; only a **new unobserved state** would | `[!]` | **the automatic path stops here.** Unless the state was declared in §1A, put it to the user with the five-part evidence and wait — never added on the agent's own authority |
| A fit completes | `[x]` | re-inject the parent plan together with per-state RMSLE against the replicate-SD noise floor, **and the list of Phase-1 signatures the system still fails to reproduce** |
| RMSLE regresses against the incumbent | `[!]` | the mechanism just encoded, or the state it was routed into, is wrong — return to the kinetics and the variables' behaviour, and to the literature where it exists, and re-diagnose. Do **not** try a different term merely to move the score. **An unreproduced Phase-1 kinetic signature *is* a licensed reason to revisit a term's functional form** — cost says nothing about which form is right; a mismatched shape does |
| A pass ends while residuals remain structured above the noise floor | stays `[~]` | ask first whether the process is **absent or mis-shaped**: if no term covers it, queue the mechanism; **if a term already covers it, queue a replacement of that term's form**. Either way, do not declare the phase done |
| A term's justification is generic, or contradicts the domain knowledge, constraints or latent-state assessment in Block 1 | `[!]` | rewrite the justification in the domain's terms, or reject the term — a term that cannot be stated as a mechanism in this domain has no usable rationale |

### 2.6 Depth discipline

The recursive-planning literature this section draws on reports that restricting maximum
reasoning depth is severely damaging on long-horizon tasks: capping decomposition at two levels
drove task success to zero, three levels to a small fraction of the unrestricted result, and
even four levels remained clearly worse than leaving depth unrestricted.

**That evidence forbids going shallower; it does not establish four as correct.** The four
levels named in §2.3 are simply how far this protocol's work naturally decomposes — level 4 is
already a single tool call — and not a budget chosen to bound cost. They are therefore an
**expected shape, not a ceiling**: flattening below them is a defect, exceeding them where the
work genuinely demands it is not. Where the file needs to stay small, the collapse rule
(§2.3, rule 3) is the instrument for that — never a shallower tree.

### 2.7 Cost

Maintaining and re-reading the inner plan adds tokens — on the order of a small multiple of
flat, unstructured prompting. The comparison that matters is not against an idealised single-pass
run but against what this protocol actually does: a multi-session build that would otherwise
re-derive its own premises, and its own list of unfinished work, on every resume.

---

## 3. Context

`odeBLP_MAIN.py` is a complete, generic ODE-fitting engine (differential-evolution
minimization of an RMSLE cost). It is **reused, not modified**, and
needs only a user-supplied `ODE_model(y, t, *params)`. This plan builds everything
*upstream* of fitting: a disciplined, domain-agnostic procedure for going from **raw data →
a single justified mechanism → an encoded ODE model**, delivered as a protocol document
**plus** reusable scaffolding code that plugs into the engine.

**Scope & approach (locked in):**

| Dimension | Decision |
|---|---|
| Deliverable | Protocol document **+** reusable, data-agnostic scaffolding code |
| Model class | **ODE / time-series only** (matches the engine) |
| Output | **One** model, built incrementally; **no** candidate-model enumeration. The finished system is emitted as a standalone **`ODE_SYSTEM.py`** containing *only* the system of ODEs |
| Model selection | **Kinetic fidelity** — does the system reproduce the Phase-1 signature of every state, simultaneously? — together with mechanistic soundness judged by the user. Residual diagnostics *locate* unmatched kinetics; they are not the objective. **No AIC/BIC, no held-out data, no score-based inclusion or removal of terms.** |
| Term inclusion | Each term requires a **Phase-1 data signature** and a **stated relationship between the variables**, in the domain's terms, with a short neutral note of where that reasoning came from. Supporting evidence is **supplemental, never a precondition**; the **functional form comes from the kinetics, not from citability**. A term is refused only if it **contradicts** the established behaviour of the variables |
| Environment | **Internet access expected** — Claude Code searches for evidence about the variables and records what it finds. Evidence is supplemental, so a term with none is still admitted |
| Structure | **Fully connected, no sinks (connectivity)** — all states coupled into one system; every equation has an input and an output feeding another equation, so no equation is a terminal node. Connectivity, not mass conservation — efficiency/metabolic losses may be non-conserved |
| Autonomy | **Autonomous through the first fit, then user-gated refinement** — Phases 0–4 run end-to-end; at each Phase-5 pass the user decides whether to keep refining for a better fit. Two invariants are **auto-enforced without approval**: **no sinks** (*that* a sink must be closed is structural, never a literature question; the connecting coupling is determined from the kinetics and the variables' known behaviour and auto-added, **routed to a state already in the system**) and **best-fit parameters** for the current structure. **Introducing an unobserved state is never auto-enforced**: unless the user declared it in §1A, it requires an explicit user decision with the supporting evidence presented (§1B). Full audit trail throughout. |
| Context management | **Two-level planning (§2)** — the phases below are the *outer* plan (static, identical on every dataset); a single living markdown file, **`RUN_PLAN.md`**, is the *inner* plan, carrying the current position, the queued work, the reasoning behind it, and the invariant status across context compactions and session boundaries. **Markdown only — no additional module.** |

---

## 4. Deliverables

Two distinct kinds of file, deliberately kept apart: **scaffolding** is written once and reused
on every dataset (dataset-independent, configured per run from §1, never hard-coded), while
**run outputs** are generated fresh by each run and *are* the result for that dataset.

### A. Scaffolding (static, dataset-independent — written once, reused every run)

| File | Role |
|---|---|
| `MECHANISTIC_MODELING_PROTOCOL.md` | The methodology/SOP: phases, decision rules, input contract, justification & audit-trail spec. Central deliverable. |
| `mech_eda.py` | Generic diagnostics: per-timepoint stats, trajectory & phase-portrait plots, **signature extraction** (growth/decay, saturation, oscillation/damping, lags, conservation). Emits a machine-readable *signature report*. |
| `mech_library.py` | Domain-agnostic **term library**: canonical ODE building blocks, each annotated with the data signature, the class of mechanistic rationale that would justify it, **and how it contributes an inter-state coupling (an output edge into another equation)** so the system stays connected. Reference the protocol draws from when justifying a term. |
| `mech_model.py` | Assembles the **single** model term by term into a toolkit-ready `ODE_model(y, t, *params)` and auto-proposes `bounds`, `params_trans`, `init_cond`/`ic_idx`, `error_types`. **`params_trans` is assembled per parameter from the scale Claude Code determined for it (§5, Phase 3) — `log10` and `linear` may be mixed within one system — or from the user's §1A override where one was given; it is not a uniform default.** **Enforces the fully-connected / no-sink rule as a connectivity check**: validates that the coupling graph is connected and that **every state has at least one outgoing coupling that feeds another equation** (no terminal/sink node and no isolated state), before a model is accepted for fitting. It does **not** require mass conservation of every efflux. **Writes the assembled system to `ODE_SYSTEM.py`** (equations only); the metadata it proposes (`bounds`, `params_trans`, `init_cond`/`ic_idx`, `error_types`) is emitted separately and logged, and is **not** written into `ODE_SYSTEM.py`. |
| `mech_fit.py` | Fit driver wrapping `odeBLP_MAIN`: point fit (`n_boot=0`) and per-state residual diagnostics. **Imports `ODE_model` from `ODE_SYSTEM.py`** (by path, via `importlib`) rather than holding its own copy, so the model that is fitted and the file on disk cannot diverge. Resolves the fit's **worker count** — the §1A value if the user gave one, otherwise half the cores available on the machine (§5, Phase 4) — and reports it. After the fit it **saves the final parameter estimates to `fitted_params.npy`** — natural scale, in `ODE_SYSTEM.py`'s parameter order — taken from `DE_Results(...)["Full ODE Parameter Estimates"]`, **never** from `DE_Generalized`'s return, which is on the search scale (§5, Phase 4). |
| `audit_log.py` | Audit-trail utility: writes one **cumulative JSON log** (source of truth, keyed by phase/pass) capturing every term — variable-relationship rationale, provenance note, citations where they exist, inter-state coupling (which states it feeds), fit impact — plus per-pass metadata, and **renders `summary.md` from it** (markdown, equations in inline LaTeX) — from the same JSON as the log itself, so the record and the report cannot drift. `summary.md` converts to a publication-ready PDF with any standard markdown converter. |
| `run_protocol.py` | Orchestrator: **discovers the data file(s)** in the working folder (single or multiple) and calls `timeseries_pull` / `observedData_pull` on each, appending the per-state arrays in `ODE_SYSTEM.py` state order — no merge, no combined frame; runs Phases 0–4 autonomously, then drives the **user-gated** Phase-5 refinement and final reporting, using the §1 domain input. |
| `RUN_PLAN_TEMPLATE.md` | Static template for the **inner plan** (§2): the **root-context & invariant block** (§2.1), the phase-tree skeleton, and the position / observation blocks, together with the format rules and transition protocol that keep it bounded and current. Copied to `RUN_PLAN.md` at Phase 0 and filled in as the run proceeds. Contains no dataset content and is never edited per run. |

### B. Generated run outputs (produced per run — these are the results)

| File | Role |
|---|---|
| **`ODE_SYSTEM.py`** | **The system of ODEs — and nothing else.** Contains only `ODE_model(y, t, *params)`, preceded by a header comment stating the **state order** (`y[0]=…`, latent states last) and the **parameter order**, with **a short comment glossing what every parameter represents** (its role/meaning and, where known, units). Generated by `mech_model.py`; **imported and executed by `mech_fit.py`** — this file *is* the model `odeBLP_MAIN.py` integrates. Regenerated (overwritten in place) whenever the structure changes, so it always reflects the current model. |
| **`fitted_params.npy`** | The **final fitted parameter vector**, in **natural (untransformed) scale** and ordered to match `ODE_SYSTEM.py`'s **`Param order`** header exactly — so it splats straight in as `ODE_model(y, t, *np.load('fitted_params.npy'))`. Saved by `mech_fit.py` after the fit; overwritten in place on each refit so it always pairs with the current `ODE_SYSTEM.py`. Together, `ODE_SYSTEM.py` (structure) + `fitted_params.npy` (numbers) fully specify the runnable, fitted model. |
| cumulative JSON audit log | Source of truth: per-term justifications, citations, inter-state coupling map (which states each state feeds), fit impact, per-pass metadata (§6). |
| **`RUN_PLAN.md`** | The **inner plan** for this run (§2): the **root-context record** — §1A plus the Phase-0 inferences, carried verbatim (§2.1) — followed by the invariants with their current status, the tree of completed and queued work with per-node reasoning, the current position, and the last three observation *pointers*. Rewritten by Claude Code at every node transition and **read first whenever a session resumes**. Completed subtrees collapse to a single line pointing into the audit log, so the file's length tracks the depth of the active path rather than the number of steps taken. Where the audit log records *what was decided*, `RUN_PLAN.md` records *what is left to do and why*. |
| `summary.md` | Rendered from the JSON: final ODE system in professional LaTeX, per-term justification table, **parameter table with a description of what each parameter represents** (mechanistic meaning, units where known, estimate, bounds, **and the scale it was searched on**) **and, for every parameter, the justification for its search bounds *and* for that scale** — with a neutral note of where each came from — reported values, the data, or Claude Code's reasoning, recorded without ranking. **Where an interval extends beyond values reported in the literature, the table carries a clear note against that bound — `outside reported range` — with the reported range it exceeds**, bibliography, refinement-pass history. |
| EDA plots + signature report | From `mech_eda.py` (Phase 1): trajectory plots, phase portraits, structured per-state/per-pair signature report. |
| fit overlays, residual diagnostics, cost history | From `mech_fit.py` / `DE_Results` (Phases 4–5). |

> **Where the ODE system lives:** `ODE_SYSTEM.py` is the single executable model of record.
> `mech_model.py` *builds* it, `summary.md` *typesets* it in LaTeX, and the audit log *justifies*
> it — but only `ODE_SYSTEM.py` is what the engine runs.

**Contract for `ODE_SYSTEM.py`.** It contains the state/parameter-order header — **including a
per-parameter comment stating what each parameter represents** (its mechanistic role and units
where known) — and the single
function `ODE_model(y, t, *params)` returning the list of derivatives (plus a `numpy` import
only if a term requires one). It contains **no** `bounds`, `params_trans`, `init_cond`,
`ic_idx`, `error_types`, fitting calls, plotting, or data loading — that
metadata lives with `mech_model.py` and the audit log. The signature matches exactly how the
engine calls the model, `lambda t, y: ODE_model(y, t, *ode_params)` (`odeBLP_MAIN.py:173/599/699`).
The file is generated, marked *do not hand-edit*, and rewritten by `mech_model.py` on every
structural change. Illustrative shape only — the actual system is whatever Phase 2 builds:

```python
# ODE_SYSTEM.py  (generated by mech_model.py — do not hand-edit)
# State order:  y[0]=x0, y[1]=x1, y[2]=x2  (latent states last)
# Param order:  p0, p1, p2
# Parameters:
#   p0 - <what p0 represents / role in the mechanism> [units]
#   p1 - <what p1 represents / role in the mechanism> [units]
#   p2 - <what p2 represents / role in the mechanism> [units]
#
# Abstract structural skeleton only. Each equation carries an incoming coupling
# and an outgoing coupling into another equation, so the coupling graph is
# connected with no terminal node. The concrete terms are whatever Phase 2 builds.

def ODE_model(y, t, *params):
    x0, x1, x2 = y
    p0, p1, p2 = params

    dx0 = <incoming coupling> - <outgoing coupling into another state>
    dx1 = <incoming coupling> - <outgoing coupling into another state>
    dx2 = <incoming coupling> - <outgoing coupling into another state>

    return [dx0, dx1, dx2]
```

> The block above is an **abstract structural skeleton only** — placeholders, not a real model;
> the actual states, terms, and couplings are whatever Phase 2 justifies from the data and
> the variables' behaviour. The essential point is topological: in a correct system **every equation has both
> an incoming and an outgoing coupling to another equation**, so no state is a terminal sink and
> no bookkeeping / reservoir state is introduced.

---

## 5. The protocol (Claude Code runs Phases 0–4 autonomously; Phase 5 refinement is user-gated)

### Phase 0 — Input contract & framing
Locate and read the data file(s) in the working folder — **one dataframe per file, left as
they are.** There is **no merge, no join, and no combined frame.** `timeseries_pull` and
`observedData_pull` are called **on each file**, pulling exactly the columns that file holds, and
their returns are appended into three lists — `sample_times`, `unique_times`, `obs_data` — **in
`ODE_SYSTEM.py` state order**. That is the whole of the data assembly.

This is the engine's native shape: each state carries its own time array and its own value array,
`CostFunction` pairs them state by state (`odeBLP_MAIN.py:208`), and the integration grid is the
**union** of all states' times (`:163`) — so states on different schedules, with different numbers
of observations, need no alignment. Two details of the pulls matter when appending: given a single
time column `timeseries_pull` returns **bare arrays** rather than lists (`:64-65`), so its returns
are *appended*, not concatenated; and both pulls apply `.dropna()` per column (`:60`, `:92`).

**Per-state pairing invariant.** For each state, the time column pulled for it must have exactly
as many non-NaN entries as its value column, in the same row order. That pairing is all the engine
requires; nothing is required *across* states. Where one file holds several states on one complete
shared schedule, name that time column once per state — `timeseries_pull(df, ["Time", "Time"])`.
A state with missing observations needs its own time column so the counts still match.

**Never join on time.** Beyond being unnecessary, a join forces a common grid whose NaN holes break
the per-state pairing, and — because replicates *are* repeated time values — multiplies them into a
cartesian product, destroying the replicate structure the very next inference step reads
(`CostFunction:214`).

From the data, infer the time variable, the state variables, the **replicate structure** (repeated time
values), and provisional **units/scales**. Determine which states are **observed** from the
columns present. **Record the user's §1A declaration of unobserved states** — named,
"none", or blank — and then make an explicit **assessment of whether an additional
unobserved (latent) state is mechanistically necessary**, classifying the result:

- **Declared by the user** — carried into the model as given (encoded via `obs_idx` in
  Phase 3, latent states ordered last).
- **Not required** — the observed states can account for the dynamics; recorded as such.
- **Undeclared but apparently required** — a hidden driver the user did not anticipate.
  This is a **proposal, not a decision**: it is written to the audit log and to
  `RUN_PLAN.md`, and it is put to the user with its evidence (below). Phases 0–4 otherwise
  run autonomously; **this is the one question Phase 0 may have to stop and ask.**

**What must accompany an undeclared latent-state proposal.** Enough for the user to decide
on an informed basis, never a bare assertion: (1) **what the state represents** in the
declared mechanism; (2) **why the observed states cannot account for the dynamics without
it** — the specific Phase-1 signatures that go unexplained; (3) **supporting evidence where it
exists** — experimental studies, prior models or simulations in this domain that carry the same
state; where none exists, the kinetics the observed states cannot reproduce together with Claude
Code's reasoning, labelled as such. **The absence of literature is neither a reason to withhold
the proposal nor a reason to add the state** — the user decides either way; (4) **what it would
couple to**, satisfying the no-sink rule; and
(5) **the consequence of declining** — which behaviour the model will then not reproduce.
If the user declines, that limitation is **recorded explicitly** in the audit log and the
final report rather than worked around.

Also record the user-supplied domain/mechanism, any optional domain knowledge, and any unit
overrides. All of this is written to the audit log and bounds every later term choice.

Finally, **instantiate the inner plan**: copy `RUN_PLAN_TEMPLATE.md` to `RUN_PLAN.md`, write its
**root-context record** — the §1A inputs together with every inference just made above, verbatim
rather than summarized (§2.1) — and emit the depth-1 phase plan (§2). From this point on `RUN_PLAN.md` is rewritten at every node transition and is the first file read on resume.

### Phase 1 — Diagnostics & signature extraction (`mech_eda.py`)
Compute and **plot**, then distill to a structured *signature report* per state and per
state-pair. The per-timepoint summary statistics play **two distinct roles** — they are not
all inputs to feature detection:

- **Central tendency — mean (default), or median** when replicates are skewed/outlier-prone:
  collapses replicates into one trajectory per state. This is the curve **all shape-based
  signature detection runs on**.
- **Dispersion — SD and CV:** quantifies replicate noise and does **not** itself detect
  dynamical features. **SD** is a **significance gate** — a candidate feature (e.g., a small
  peak) smaller than the local replicate SD is treated as noise, not signal. **CV (= SD/mean)**
  characterizes the **noise model** (≈constant CV ⇒ multiplicative; ≈constant SD ⇒
  additive) and flags states whose relative noise grows near zero. It is **reported, not
  decisive**: `error_types` defaults to `log10` for every state (Phase 3), and this finding is
  what the user consults if they want to override that default for a particular state.

**Shape-based signature detection — run on the central-tendency trajectory, gated by SD:**
net growth/decay/drift; **plateau/saturation**; **oscillation** (period via
autocorrelation/FFT) and **damping** (successive-peak ratio: damped / sustained / growing);
overshoot; multiple timescales; approach-to-equilibrium vs. unbounded; **lags/leads** between
states (cross-correlation); **conserved combinations**; smoothed numerical `dy/dt` for term
hints. Trajectory plots and phase portraits accompany the report, with SD shown as error bars.

### Phase 2 — Build the single model, term by term (`mech_library.py` + `mech_model.py`)
Start from **balance laws**: each state's rate = sum of source / transfer / loss terms.

**Decompose the whole phase before building any of it (§2.4).** First write the **complete ordered list of state equations** into `RUN_PLAN.md` — one subtask per state, ordered from the Phase-1 signature report with **driver states first** (those that lead others in cross-correlation) and dependent states after. Then build **only the head of that list**, and on returning to the phase node **refine the remaining subtasks** in light of what building the head established: the first equation typically settles a reusable auxiliary expression or a recurring source / turnover pattern, and refining is where that regularity is recognised **once** and applied to the rest rather than rediscovered per equation. The list of what remains is therefore always on disk, never held only in context.

Within an equation, add terms **one at a time**, and for **each** term record:
1. the **data signature** that motivates it (from Phase 1),
2. an explicit **mechanistic/domain justification** (why this process exists in the system —
   e.g., biologically: "intrinsic reproduction of population A"; chemically: "second-order
   reaction of A with B"; physically: "linear damping/friction"), and
3. **supporting evidence about the variables** — what is known about the entities themselves
   that bears on whether they interact and in which direction, located via live internet search
   and recorded as citations. This is evidence about the **variables, not about equations**:
   prior ODE models carrying the same term are **one permissible source among several, never
   the preferred one and never required**. Evidence is **supplemental** — where none is found,
   that is recorded and the term stands on its rationale and its kinetics. In every case record
   a short **neutral note of where the reasoning came from**, including that Claude Code
   reasoned it directly from the variables' known behaviour.
   *(Claude Code performs this search directly with its web tools; it is an agent capability,
   not a scaffolding module.)*
4. **the alternative forms that share this data signature** — the other library rows the
   Phase-1 evidence supports equally well — and **why this form was chosen over them**. **No
   form is preferred a priori**; the requirement is only that the alternatives be named at
   admission, so a later refinement pass has them on record rather than re-deriving them. **While searching, capture any reported values or ranges for
   the term's parameters** — measured rate constants, half-lives, half-saturation constants,
   efficiencies, or the ranges used by prior ODE models in the domain. These become **part of**
   the evidence for the parameter's search bounds **and for the scale that search runs on** in
   Phase 3 — one input among several, alongside the kinetics and the observed scales, and
   **never a ceiling on the interval** (Phase 3). How widely the reported values are spread,
   and whether the domain itself quotes the quantity in log units, **informs** `log10` versus
   `linear` — and they are recorded then; gathering them here costs nothing extra, because the
   sources are already open.

A term is admitted if **both gates** hold: (1) it has a Phase-1 data signature, and (2) it
respects the §1 constraints **and the fully-connected/no-sink rule** — the term must help
ensure that **every state has at least one incoming and at least one outgoing coupling to
another equation**, so no state is a terminal sink and the coupling graph stays connected.
Every admitted term additionally **records** its variable-relationship rationale and a short
neutral provenance note (above). Those are a record for the user's judgement, **not a third
gate**.

**The kinetics choose the form.** Which variables interact, and in which direction, comes from
the mechanism; **the functional form is chosen from the Phase-1 signature, and never from what
is citable**. A form selected because the literature commonly uses that form has been chosen on
the wrong basis, and a widely-published form carries no advantage over an unpublished one.

**A term is refused only when it is contradicted, never when it is merely unprecedented.** A
relationship no one has yet written about is admissible whenever the kinetics support it and
nothing known about the variables stands against it; the rationale is recorded and the user
judges. What *is* refused is a term that **contradicts the established behaviour of the
variables** — one asserting that a variable acts on another in a direction opposite to its
known role. Such a refusal is logged with the behaviour it contradicted.

Where a state would otherwise have no output, the required coupling is **determined from the
kinetics and from what is known about the variables** and encoded, routed to a state already in
the system. This is a connectivity requirement, **not** mass conservation: conversion-efficiency
and metabolic losses need not be tracked into a destination. A new state is introduced **only**
when the data, with supporting evidence where it exists, indicate a genuine hidden driver
— never as a void-filler — and, **unless the user
declared it in §1A, only after the user has been asked and has agreed**, with the evidence
set out as Phase 0 requires. Claude Code does not add an undeclared unobserved state on its
own authority at any point in the protocol. The result is **one** coherent,
connected system of equations.

**Every term is justified in the domain's own terms, against the root-context record.**
The recorded rationale is not satisfied by a generic dynamical description: it must name the
process **as it operates in the declared mechanism** (§1A), and must be consistent with the
domain knowledge, the declared constraints and the latent-state assessment held in
`RUN_PLAN.md` Block 1 — not merely with the shape of the data. The node's `domain:` line
(§2.3, rule 7) is where that reading is stated, and it is re-checked before the node closes,
so the framing §1 set still governs the term admitted at the last refinement pass.

**Term library (canonical, domain-agnostic) — each row pairs a signature with the kind of
mechanistic rationale required to justify it. The "Coupling" column states how the term
contributes an inter-state coupling so that no equation is left a terminal sink:**

| Class | Term | Data signature | Example mechanistic rationale | Coupling (keeps system connected) |
|---|---|---|---|---|
| Self-dynamics | exponential growth `r·x` | early near-exponential rise; rebound after depletion | intrinsic self-reproduction / autocatalysis | internal to `x`; an inflow that pairs with a coupling term for the outflow |
| Self-dynamics | logistic `r·x(1−x/K)` | rise then plateau; damped oscillation to equilibrium | self-limited growth under finite capacity | internal self-limitation; not itself a coupling |
| Transfer | mass-action `a·x·y` | coupled rise/fall with a **lag** between two states | encounter-driven interaction / second-order reaction | couples `x`↔`y`: outflow from `x`, inflow to `y` (efficiency factor `e` optional; losses need not be conserved) |
| Transfer | saturating `a·x·y/(1+a·h·x)` | interaction effect **plateaus** at high donor | finite processing/handling rate; enzyme saturation | couples `x`→`y`: gives `x` an output and `y` an input |
| Transfer | Hill `a·xⁿ/(Kⁿ+xⁿ)` | sigmoidal, switch-like response | cooperative binding / thresholded activation | couples `x`→`y`: gives `x` an output and `y` an input |
| Conversion | linear conversion `m·x` (`x→z`) | exponential decline of `x` with rise in `z` | first-order conversion / maturation / state change | couples `x`→`z`: `x` outflow appears as `z` inflow |
| Conversion | density-dependent `d·x²` (`x→z`) | faster-than-exponential decline at high density | crowding / self-interaction routed to another state | couples `x`→`z` where the kinetics and the variables' known behaviour identify the real destination |
| Coupling-to-existing-state | onward coupling `f(x,·)` into a state already present | a state that would otherwise have no output | the real process by which `x` acts on another modeled variable, identified from the kinetics and the variables' known behaviour | gives `x` an outgoing edge into an **existing** state — the default fix for an apparent sink |

> **There is no "Loss" class, but "no sink" does not mean "conserve every efflux."** What other
> frameworks model as a pure loss/sink is handled here by giving the state a **real outgoing
> coupling to another equation**, determined from **the kinetics and from what is known about
> the variables involved** — the genuine mechanism by which that variable acts on the rest of
> the system, with any supporting evidence recorded as supplemental. Route the coupling to a
> state **already present**. Introduce a
> **new state only** when the data indicate a **genuine hidden driver** the observed
> states cannot explain — **never** merely to give an efflux "somewhere to go." Efficiency and
> metabolic losses may remain non-conserved; the invariant is connectivity, not mass balance.

(`mech_library.py` stores each block's symbolic form, parameters, positivity, signature,
rationale class, and **the inter-state coupling it provides (its outgoing/incoming edges)** —
extensible by adding rows.)

### Phase 3 — Encoding (`mech_model.py` → `ODE_SYSTEM.py`)
**Write the assembled system to `ODE_SYSTEM.py`** — the state/parameter-order header plus
`ODE_model(y, t, *params)`, and nothing else. This is the file the engine will run. The
metadata below is emitted *alongside* it (and into the audit log), deliberately **not** written
into it, so `ODE_SYSTEM.py` remains purely the system of ODEs:
- **State order** matches `obs_data` order; observed states → `obs_idx`; any **latent**
  states placed last (per the engine's note) and reconstructed via `obs_idx`. **This ordering is
  exactly what the `ODE_SYSTEM.py` header must document** (`y[0]=…`, latent last), since it is
  the contract between the file and `obs_data`/`obs_idx`.
- **Parameter order + descriptions.** The header also lists the parameters in order and, for
  **each**, a short comment stating **what it represents** (its mechanistic role, drawn from the
  Phase-2 term justification, and units where known). The description text comes from the
  audit-log per-term entry, so it is identical to what the `summary.md` parameter
  table shows.
- **`init_cond`** from observed initial values; flag for estimation via `ic_idx` if the
  initial state is unobserved/noisy.
- **`bounds`** auto-proposed from the data scales and from the parameter values gathered
  during the Phase-2 evidence search, on the scale chosen for that parameter (below). Keep
  bound widths above the engine's `1e-3` parameter discretization (`CostFunction`,
  `odeBLP_MAIN.py:117`) — that discretization applies to the value the search manipulates, so
  check the width on **whichever scale the parameter is actually searched**.
  - **Every bound carries a justification.** A search interval is a claim about where the
    parameter can physically lie, so it may not be chosen arbitrarily. For **each**
    parameter record *why this interval* and **where it came from**. The three bases are
    **co-equal** — which one applies is a fact about what evidence exists, **not a ranking**:
    1. **Literature evidence** (`literature`) — measured values, reported ranges, or the
       intervals used by prior ODE models in the declared domain, from experiments,
       simulations or modelling studies, cited. The interval should contain the reported
       values with room around them, not merely touch them.
       - **A reported range says where a parameter has been *observed*, not where it can
         *be*.** Where the kinetics require a value outside the published range, **the
         interval follows the kinetics** — widened to contain what the data demand, with the
         discrepancy from the reported values recorded and flagged (below). **A literature
         range is never a ceiling on the search.**
    2. **Derived from the data** (`derived_from_data`) — a bound implied by the observed
       scales, timescales or baselines (e.g. a turnover rate bracketed by the observed
       relaxation time). State the derivation, not just the number.
    3. **Reasoned** (`reasoned`) — where neither of the above is available, give the
       reasoning: what the parameter means, why the interval is wide enough not to exclude
       the plausible value, and why it is narrow enough to be useful.
    Record which basis applies as a **plain statement of provenance, without prejudice**. A
    bound resting on reasoning is **not** a lesser bound, and is never presented as one.
  - **Bounds that bind are reported.** If a fitted parameter settles against a search bound,
    the bound — not the data — is determining the value. Flag it. **Widening is the normal
    response**: record the new interval and what the kinetics required. Keep the limit only
    where something about the parameter genuinely makes values past it impossible, and say
    what that is. **A bound is never held narrow merely because the wider interval would
    leave reported values behind.**
- **`params_trans` — the search scale is decided per parameter, not fixed in advance.** There
  is **no blanket log-scale default.** For **each** parameter Claude Code determines whether the
  search runs on `log10` or on `linear`, from the evidence gathered in Phase 2, the kinetics
  and the data, and records that decision with its reasoning exactly as it records a bound. A
  mechanistic system routinely mixes the two, and a single system may therefore carry some
  parameters on the log scale and others on the linear scale. The scale is chosen to match what
  the parameter **is**; it is never applied uniformly for convenience.
  - **Indications for `log10`:** the plausible range spans **one or more orders of magnitude**
    — reported values differ by decades across studies, or the domain quotes the parameter in
    log units; the parameter is a strictly positive rate constant, half-saturation constant or
    affinity known only to within a *factor* rather than an increment; or the natural-scale
    interval would be dominated by its top decade, making a factor-of-ten difference near the
    bottom of the range effectively invisible to the search.
  - **Indications for `linear`:** the literature pins the parameter to a **narrow range inside a
    single order of magnitude**; the parameter is a bounded fraction or dimensionless quantity
    with a natural interval (a conversion efficiency or yield in `[0,1]`, a Hill coefficient
    over a small integer range); or the parameter may legitimately be **zero or negative**,
    where a log transform is undefined or the interval straddles zero.
  - **Scale and bounds are chosen together.** They are one decision about where the parameter
    lives, not two: a `log10` parameter needs a strictly positive lower bound, and the
    resolution the search actually achieves depends on the scale the interval is expressed on
    (see the discretization note above). Fix the scale first, then state the interval on it.
  - **Every scale carries a justification, recorded like a bound.** Each parameter logs
    `scale: log10|linear` with `scale_basis: literature|derived_from_data|reasoned` and a
    one-line justification, with a neutral note of where it came from — reported values, the
    data, or Claude Code's reasoning — recorded **without ranking** (§6) — and the scale
    appears in the
    `summary.md` parameter table beside the bounds. A scale asserted without a basis is as much
    a defect as an unjustified bound.
  - **User override (§1A).** If the user set the **parameter search scale** in §1A, that choice
    is honoured as given and Claude Code does not override it: `all log10` (the protocol's
    former default) forces `params_trans=['log10', …]` for every parameter, `all linear` forces
    the converse, and naming individual parameters fixes those while the rest remain Claude
    Code's judgement. Where a forced scale is invalid for a particular parameter — a log scale
    on one whose plausible interval includes zero or negative values — Claude Code **says so
    and asks**, rather than silently resolving it either way. A user override is recorded with
    `scale_basis: user_specified`.
  - **Revisited when the fit says so.** If a parameter is poorly identified, pins against a
    bound, or the fit is unable to resolve it at the granularity the scale affords, the scale
    is a legitimate thing to reconsider at a Phase-5 pass — re-justified and re-logged like any
    other change, and **not** flipped merely to move the cost.
- **`sparsity_map` is not used — always `None`.** The protocol does not derive, propose or
  pass a sparsity pattern; `None` is a valid value for the engine and is what it receives.
  A sparsity map is a solver-performance option, not part of the mechanism: it changes how
  fast the system integrates, never what the system *is*, so it has no place in a protocol
  whose every choice must carry a mechanistic justification. **This is left to the user.**
  Once the plan is complete, the coupling structure needed to build one is already recorded
  in the audit log's `coupling` field, so anyone refining the system offline can construct
  and pass a sparsity map themselves without re-deriving anything.
- **`error_types`** — **`log10` for every state by default**, unless the user overrode the
  **error scale** in §1A. This default is unchanged and is independent of the per-parameter
  search scale above: the two settings answer different questions — how the *search space* is
  parameterized versus how the *residuals* are weighted. Fitting on the log scale weights every state by *relative* error, so a state
  measured in the thousands and one measured in single digits contribute comparably and the
  fit is not captured by whichever variable carries the largest magnitude. That is precisely
  what matching the kinetics of **all** states at once requires.
  - **Zeros and values below detection.** `log10(0)` is not a measurement. A state containing
    zeros, or values beneath an assay floor, needs that **floor applied and recorded in the
    run context** (§2.1, Block 1 §B) before it can be fit on the log scale. Where no
    principled floor exists, that state is the one legitimate case for a `linear` override —
    a **user decision** under §1A, recorded and justified like any other.

### Phase 4 — Fit (`mech_fit.py`, `n_boot=0` first)
`mech_fit.py` **loads `ODE_model` from `ODE_SYSTEM.py`** (by path) and passes that object —
together with the Phase-3 metadata — to `DE_Generalized(..., n_boot=0, rmsle_return=True,
ODE_names=[...], plot_cost_hist=True)`. What is fitted is therefore exactly the system written
on disk, never a separate in-memory copy. Inspect total and per-state RMSLE and overlay fits via
`DE_Results` — read as **diagnostics that localise which kinetics are not yet matched**, and
not as the quantity the protocol is optimising (see the objective statement in the header). `DE_Generalized` returns its parameter vector **on the search
scale** — `odeBLP_MAIN.py:430` returns `optimized_full.x`, and the `log10` un-transform happens
inside `CostFunction` on a value that is never returned. That vector is therefore used only to
feed `DE_Results`. The natural-scale estimates are
`DE_Results(...)["Full ODE Parameter Estimates"]` (`odeBLP_MAIN.py:647`), which re-applies
`params_trans` to it. **`fitted_params.npy` is written from that key and from no other source**,
in `ODE_SYSTEM.py`'s parameter order, overwriting any prior version so the file always pairs
with the current structure.

**Parallelism — half the machine by default.** The differential-evolution fit is the one
expensive step and it parallelises across cores. Claude Code **must not take every core on
the device**. Resolve the worker count as:

- the **§1A value** if the user supplied one — honoured as given, including a value equal
  to the full core count if that is what they ask for; otherwise
- **`max(1, floor(available_cores / 2))`** — the default, so the machine stays usable while
  a fit runs.

The resolved number is **printed at the start of the fit and recorded in the audit log with
the pass**, so timings remain interpretable afterwards. One implementation note: linear-algebra
libraries spawn their own threads inside each worker process, so N workers can become N×N
threads and silently undo the cap — constrain per-worker threading so the resolved count is
the number of cores actually used.

### Phase 5 — Refinement (user-gated, with two automatic invariants)

> **What a refinement pass is for.** A pass is **not** a trial-and-error search over terms.
> It targets a **specific kinetic feature the current system fails to reproduce**, asks the
> evidence — the kinetics first, then what is known about the variables, and experimental
> studies, prior models or simulations where they exist — what mechanism produces that feature
> in this domain, and encodes that mechanism. Claude Code has all of the data,
> the full Phase-1 signature report, and live access to the literature, so it should be able
> to identify what belongs in the system over a **small number of deliberate passes**. Terms
> are not added because they lower the cost and not removed because they fail to. **A pass is a
> test of one stated diagnosis:** if the refit does not reproduce the named signature, the
> diagnosis was wrong, and *that* is the finding — recorded as such, not absorbed into another
> round of additions. If passes start cycling terms in and out, that is evidence the
> **diagnosis** is wrong — not that more passes are needed.

Whether to keep refining is the user's call, but two invariants are
enforced by the process itself and are **not** subject to the user's stop decision — they must
hold at every pass and before the model can be finalized:

1. **No sinks (connectivity).** At each pass Claude Code checks the connectivity invariant —
   the coupling graph is connected and **every state has at least one outgoing coupling into
   another equation** (no terminal node). **That a sink must be closed is structural — it is
   never a question for the literature.** Which coupling closes it is determined the same way
   every other term is: **from the kinetics and from what is known about the variables**, with
   any supporting evidence recorded as supplemental. Claude Code adds that coupling term
   (routed to a state **already in the system**), then refits — **this does not require user
   approval**, because connectivity is a hard structural requirement, not a modeling
   preference. **This auto-enforcement extends only to couplings routed between states already
   in the system.** If no coupling among the existing states can close it and only a
   **new unobserved state** would, the automatic path stops
   there: unless that state was declared in §1A, Claude Code **pauses and asks the user**,
   presenting the same five-part evidence Phase 0 requires, and the pass does not proceed
   until the user decides. A latent state is never introduced as a bookkeeping void-filler,
   and never on the agent's own authority. The correction is justified, recorded with its
   provenance, and logged like any term.
2. **Best fit.** The current structure is always fit to convergence (the DE optimization is run
   fully), so what the user reviews — and what is ultimately finalized — is the **best-fit
   parameterization of that structure**, never a half-optimized one.

After each fit, Claude Code presents the results — fitted-curve overlays, per-state residual
diagnostics (against the replicate-SD noise floor), total and per-state RMSLE, and — stated
explicitly — **which Phase-1 kinetic signatures the system does not yet reproduce**, state by
state. For the most consequential of those, Claude Code names **the mechanism responsible for
that feature in this domain** — identified from the kinetics and from what is known about the
variables — with its data signature, rationale, provenance note and any citations. **The user — who is the judge of whether the fit
makes mechanistic sense — then decides whether to run another refinement pass or to
terminate.** The user may also **direct what the pass does** — in particular, may judge the fit
wrong and instruct Claude Code to investigate alternative functional forms for a named term or
interaction. **That instruction is a licensed trigger on its own**, and Claude Code carries it
out rather than defending the incumbent term on the grounds that its justification still
stands. The default is **one diagnosis per pass**; where the user judges the fit broadly wrong
they may **authorize a multi-diagnosis pass**, in which each defect is named separately and,
after the refit, Claude Code reports **which named signature each one resolved**.

- **User requests another pass:** a pass addresses **one named kinetic defect**, and may make
  every structural change that one diagnosis coherently requires — across as many equations as
  the mechanism touches. The bound is on the number of **hypotheses under test**, not on the
  number of lines changed. Before refitting, the pass states:
  1. **the defect** — the Phase-1 signature the system fails to reproduce, named, with its state;
  2. **the mechanism** proposed as responsible, with its rationale and provenance (Phase-2 rules);
  3. **every equation it touches**, and why each touch follows from that one mechanism;
  4. **what the refit should show** if the hypothesis holds — which named signature should appear.

  **No edit without a stated diagnosis.** A change that does not follow from the mechanism named
  in (2) is not part of the pass; an unrelated defect found mid-pass is **queued as the next
  pass**, never folded into this one.

  The moves a diagnosis may entail are **add**, **remove**, and **replace**:
  - **Add** — encode the mechanism identified for the unreproduced feature, providing a real
    outgoing coupling into another equation where the state would otherwise be a sink.
  - **Replace** — swap the functional form of a term already in the system for another carrying
    the same data signature. **Claude Code may invoke replacement on its own initiative** within
    a pass the user approved; a replacement is justified, recorded and connectivity-checked
    exactly like a new term.
  - **Remove** — drop a term whose justification no longer holds, that is, one the data or the
    variables' known behaviour no longer support, **not** one that merely fails to pay for
    itself in cost.

  Then refit and present the new results. Systematic residuals map to mechanisms as usual
  (peak miss ⇒ functional-response transfer; tail mismatch ⇒ conversion/coupling **into another
  equation** so the state is not a terminal sink; phase error ⇒ coupling; **a state whose shape
  is still wrong where a term already covers that process ⇒ the form of that term is the
  suspect, and the alternatives sharing its data signature are what to try — replace, do not
  add a second overlapping term**; a state unreproducible from the observed states ⇒ a genuine
  latent driver — which, if undeclared, is **proposed to the user with evidence rather than
  added**).
- **User terminates:** Claude Code first confirms both invariants hold — **no sinks**
  (auto-correcting if needed) and **best-fit** parameters for the current structure — then
  finalizes the model and passes it to Phase 6.

**`ODE_SYSTEM.py` is regenerated before every refit.** Any structural change — a user-approved
term **addition, replacement or prune**, or an **automatic no-sink closure correction** — causes
`mech_model.py` to rewrite `ODE_SYSTEM.py` in place *before* the model is refit. Where one
diagnosis entails several edits across several equations, the file is rewritten once, after all
of them, so what is fitted is always the complete post-diagnosis system. The canonical file therefore
always holds the current structure; the structure at each earlier pass remains recoverable from
the cumulative JSON audit log.

Every pass, every automatic closure correction, every regeneration of `ODE_SYSTEM.py`, and each
continue/terminate decision are recorded to the audit log.

**Each pass is also a node in `RUN_PLAN.md`** (§2). The **proposed diagnosis** — the named kinetic defect and the mechanism proposed for it, together with whether that entails an addition, a replacement or a prune — is written as that node's queued subtask *before* the user is asked, so a session that resumes mid-loop recovers the proposal rather than re-deriving it; the user's continue/terminate decision, and any instruction directing the pass, are recorded on the node; and an automatic no-sink closure is recorded as a **forced refinement**, distinguishable in the tree from a discretionary, user-approved structural change.

### Phase 6 — Validation & reporting
**Validation — the model is fit to every observation; no data is ever withheld.** What is
confirmed is that the system reproduces the **kinetics** of the mechanism, not that it scores
well on data it was denied:

- **(a) Kinetic fidelity across all states.** Simulate the fitted system and check it against
  the **Phase-1 signature report**, state by state and pair by pair: rise and decay phases,
  peak times and magnitudes, plateaus and saturation, oscillation period and damping,
  overshoot, lags and leads between states, multiple timescales, and approach to equilibrium.
  Every signature the report records must be present in the simulation. **A signature the
  model fails to reproduce is a mechanism the model is missing**, and is reported as exactly
  that — named, with the state it belongs to — rather than absorbed into an aggregate
  error number.
- **(b) Behavior beyond the observed window.** Simulate past the data and check the long-run
  behavior is mechanistically sensible and consistent with the connected / no-sink structure
  (e.g., no state diverges or goes negative).
- **(c) User judgement.** The user confirms the fitted dynamics make mechanistic sense for the
  declared domain. This is a required step, not a formality: the protocol relies on it in
  place of any automatic model-selection score.

**Reporting** — emit the final, fully traceable artifacts. The runnable final model is
**`ODE_SYSTEM.py`** (the system of ODEs alone, in its final form); everything else is rendered
from the JSON as **`summary.md`**, with all equations in **professional LaTeX** (inline
`$…$`), whose typeset system is the rendering of `ODE_SYSTEM.py`. Markdown converts to a
publication-ready PDF with any standard converter, so no second rendering is produced. Both carry: the final ODE system; an
**initial-conditions section** listing the initial value used for **every state** (in
`ODE_SYSTEM.py` state order), noting for each whether it was taken from the observed data or
**estimated** (flagged via `ic_idx`); the **per-term justification table** (each term with its
data signature, variable-relationship rationale, **its provenance note and any supporting
references**, and the
inter-state coupling it provides — the state(s) it feeds); the parameter table (**a
description of what each parameter represents** — its mechanistic meaning and units where
known — with its estimate, its bounds, **the scale it was searched on (`log10` or `linear`)**,
and **the justification for those bounds and for that scale**, each with a neutral note of
where it came from — the citation where literature supports it, the derivation where it came
from the data, the stated reasoning where neither was available, or the user's §1A override
where one was given — recorded **without ranking**, so a reader can tell which. **Where an
interval extends beyond values reported in the literature, the parameter table carries a clear
note against that bound — `outside reported range` — together with the reported range it
exceeds**, so it is visible at a glance which parameters were searched past published values);
the stated assumptions; a
**bibliography** of all cited literature; the **refinement-pass history**; and the **full audit
trail** (cumulative JSON + rendered markdown).

---

## 6. Justification & audit-trail specification

The audit trail is the record of *why the model has the form it does*. Claude Code runs
Phases 0–4 autonomously and then **pauses at each Phase-5 refinement pass** for the user's
continue/terminate decision; throughout, `audit_log.py` records a reviewable, override-able
trail.

**Format — JSON source of truth + generated reports.** The canonical log is **JSON** (so the
no-sink, best-fit, and provenance-record invariants are machine-checkable and Claude Code can resume
from any saved decision point); one human-readable **report is rendered from that JSON —
`summary.md`** — so the two cannot drift. **All equations are typeset in professional LaTeX** (e.g., each state equation as
`$\dot{x} = r\,x\left(1 - x/K\right) - a\,x\,y$`, individual terms inline as `$a\,x\,y$`), so
the report is publication-quality, and converts to a PDF with any standard markdown
converter.

**Layout — single cumulative log + summary.** One cumulative JSON log keyed by phase and
**refinement pass**, accompanied by a top-level rendered **`summary.md`**
(final ODE system in LaTeX, **initial-conditions section**, per-term justification table,
parameter table, bibliography, and pass history). The initial conditions are drawn from the
Phase-0/Phase-3 record (`init_cond`, `ic_idx`) so the summary states exactly what the fit
started from.

**Per-term entry:** `{plan_node, phase, pass, state_equation (LaTeX), term (LaTeX), data_signature,
mechanistic_justification, variable_relationship_rationale, basis_note (free-text provenance —
where the reasoning came from, including "reasoned directly by Claude Code"; neutral, never a
ranking), form_basis (the Phase-1 signature the functional form was chosen from) with
alternatives_considered (the other forms that signature supports, and why this one),
contradiction_check (what was weighed and found not to contradict, or the established behaviour
that caused a refusal), literature_references (citations / DOIs / URLs; may be empty),
coupling: source_state → downstream_state(s) it feeds, parameter(s): {symbol, description
(what it represents / mechanistic role), units (if known), scale: log10|linear,
scale_basis: literature|derived_from_data|reasoned|user_specified, scale_justification (why
this scale for this parameter), scale_references (citations, empty unless scale_basis is
literature), bounds,
bounds_basis: literature|derived_from_data|reasoned, bounds_justification (why this
interval), bounds_references (citations, empty only when bounds_basis is not literature),
outside_reported_range (the reported range the interval exceeds and by how much; empty when
the interval sits inside reported values, or when none were found)},
fit_metric_before/after, decision: keep|drop}`. The `parameter description` field is what the
`ODE_SYSTEM.py` per-parameter header comment and the `summary.md` parameter table
are rendered from, so both agree on what each parameter means. The `literature_references` field makes each
justification externally verifiable where evidence exists, and `basis_note` states the
provenance where it does not; the `coupling` field makes the no-sink **connectivity**
property auditable — every state names at least one downstream equation it feeds, so no state
is a terminal node. (This records connectivity, not conserved mass; efficiency losses may be
non-conserved.)

**Per-pass metadata (Phase 5):** each refinement pass additionally records
`{pass_number, plan_node, diagnosis (the named kinetic defect(s) the pass targets, the mechanism
proposed for each, and every equation touched), signatures_resolved (which named signatures the
refit actually reproduced), total_RMSLE + per-state_RMSLE snapshot,
automatic_connectivity_corrections (any
coupling auto-added without approval to fix a sink, how it was determined, and whether a new
state was required), ode_system_file (path to `ODE_SYSTEM.py` + the pass
that generated the version fitted), user_decision: continue|terminate, timestamp}`,
making the user-gated loop fully auditable. The `ode_system_file` field ties every logged fit
result to the exact system of ODEs that produced it.

**Latent-state decisions are logged as first-class entries.** Every unobserved state in the
final model records `{state, origin: user_declared|user_approved|declined, phase, pass,
what_it_represents, unexplained_signatures (what the observed states could not account for),
literature_references, coupling (what it feeds and is fed by), user_decision, timestamp}`. A
**declined** proposal is logged too, with the behaviour the model consequently does not
reproduce, so the final report states the limitation rather than leaving it implicit.

The `plan_node` field on both entry kinds is the `{#id}` tag of the `RUN_PLAN.md` node that produced the term or ran the pass (§2). It is the cross-link between the **backward** record (this log: what was decided) and the **forward** record (`RUN_PLAN.md`: what remains). Because node tags are never reused, the link stays valid for the life of the run, and every logged decision can be traced to the reasoning context that generated it.

The user can override any justification or term and re-run from that point. The final report
includes the **per-term justification table** so the completed model is fully traceable.

---

## 7. Toolkit functions reused (do not reimplement)

| Function | Location | Purpose |
|---|---|---|
| `timeseries_pull` | `odeBLP_MAIN.py:51` | extract sample/unique times |
| `observedData_pull` | `odeBLP_MAIN.py:78` | extract observed columns |
| `CostFunction` | `odeBLP_MAIN.py:112` | RMSLE cost (param discretization @117; `obs_idx`, `error_types`, `ic_idx`) |
| `DE_Generalized` | `odeBLP_MAIN.py:338` | point fit (`n_boot=0`) |
| `DE_Results` | `odeBLP_MAIN.py:544` | fitted curves, parameter table, plots |

Required model signature: `ODE_model(y, t, *params)` (engine calls it as
`lambda t, y: ODE_model(y, t, *ode_params)` — `odeBLP_MAIN.py:173/599/699`). **This function is
supplied by `ODE_SYSTEM.py`**, the sole generated file holding the system of ODEs (§4B).

---

## 8. Verification (success criteria)

- **Scaffolding is generic:** `mech_eda.py` / `mech_library.py` / `mech_model.py` /
  `mech_fit.py` run on an arbitrary `(time + states)` table with no dataset-specific code;
  switching datasets requires only editing §1, not the code. `ODE_SYSTEM.py` is the
  *dataset-specific output* of a run — which is precisely why it is not part of the scaffolding
  set and is regenerated rather than edited.
- **Data was pulled, not merged:** `sample_times`, `unique_times` and `obs_data` are lists in
  `ODE_SYSTEM.py` state order, assembled by calling `timeseries_pull` / `observedData_pull`
  **per file** and appending their returns (§5, Phase 0). **No join on time was performed and no
  combined frame was built**, and the per-state pairing invariant holds — for every state,
  `len(sample_times[i]) == len(obs_data[i])`. This is checked explicitly rather than left to
  surface as a fit error: a merge that happens to leave two states with coincidentally equal
  lengths pairs one state's values against another's timepoints **silently**, converging to a
  fit that nothing else in this list would flag.
- **Single executable model of record:** `ODE_SYSTEM.py` exists, imports cleanly on its own,
  and defines exactly one `ODE_model(y, t, *params)` with no fitting, metadata, plotting, or
  data-loading code; it is the only model object passed to `DE_Generalized` / `DE_Results`; and
  its equations agree term-for-term with the LaTeX system in `summary.md` and the audit log.
- **Fitted parameters are portable:** `fitted_params.npy` exists, its length equals the parameter
  count in `ODE_SYSTEM.py`'s `Param order` header, its order matches that header, and its values
  are natural (untransformed) scale — so `ODE_model(y, t, *np.load('fitted_params.npy'))`
  reproduces the fitted trajectories. The summary additionally reports the **initial conditions**
  used for every state.
- **Every parameter is documented:** each parameter in `ODE_SYSTEM.py`'s `Param order` has a
  per-parameter comment describing **what it represents** (mechanistic role, units where known),
  and the same description appears in the `summary.md` parameter table — both rendered from
  the single audit-log JSON so they cannot disagree.
- **Every search bound is justified:** each parameter records *why its interval was chosen* —
  `literature` (with citations), `derived_from_data` (with the derivation), or `reasoned`
  (with the argument) — and that justification appears in the `summary.md` parameter table,
  recorded as provenance **without ranking**; a bound resting on reasoning is not shown as a
  lesser one. No bound is presented without a basis, and a bound the fit settles against is
  flagged rather than left to look like an estimate.
- **Kinetics, not the literature, set the search interval:** **no bound was narrowed to keep
  it inside a reported range**, and every interval extending beyond published values is
  flagged `outside reported range` in the parameter table, with the range it exceeds, so the
  user can judge the fitted value.
- **Every search scale is inferred and justified:** `params_trans` is built **per parameter**,
  each entry recording `scale` (`log10` or `linear`) with a `scale_basis` of `literature`,
  `derived_from_data`, `reasoned` or `user_specified` and a justification, shown in the
  `summary.md` parameter table. **No blanket log-scale default is applied** — a system in which
  every parameter is `log10` is acceptable only if each was *individually* justified as such, or
  the user forced it in §1A. Where the user specified a scale, the logged `params_trans` matches
  it exactly; where they did not, the scale reflects Claude Code's own reading of the
  parameter's nature — the kinetics, the observed scales, and reported values where they exist
  — and mixed `log10`/`linear` entries within one system are expected rather than anomalous.
- **One justified model:** the protocol yields a single ODE system in which **every term**
  has a logged data signature **and** a variable-relationship rationale; no AIC/BIC is used.
- **Kinetics chose the form:** every term records the Phase-1 signature its functional form was
  chosen from (`form_basis`). No term's form was selected because that form is common in the
  literature, and no widely-published form was preferred over an unpublished one on that ground.
- **Evidence is disclosed, not required:** every term records its rationale and a neutral
  provenance note saying where that reasoning came from — published work on the variables, a
  prior model, or Claude Code's own reasoning — and the report includes a bibliography of
  whatever sources were found. **No term was refused for lacking a reference**, and terms
  resting on reasoning alone are shown as such, without prejudice.
- **Refusals were contradictions:** every refused term is logged with the established behaviour
  of the variables that it contradicted. No term appears in the log as refused for being
  unprecedented.
- **Fully connected, no sinks (connectivity):** the state-coupling graph is connected (no
  isolated state), and **every state has at least one outgoing coupling that feeds another
  equation** (no terminal/sink node). Checked on the coupling graph (every node has in- and
  out-degree ≥ 1 and the graph is connected) and auditable via the `coupling` field in the
  audit log. This is a topological check, **not** mass conservation — efficiency/metabolic
  losses may be non-conserved. The invariant is **auto-enforced at every refinement pass and
  before finalization**: Claude Code determines the real coupling that closes an apparent sink
  from the kinetics and the variables' known behaviour, and adds it without user approval —
  **routed to a state already in the system**. Closure that would require a new unobserved state is **not** auto-applied; see
  the latent-state criterion below.
- **Inner plan is complete & current:** `RUN_PLAN.md` exists, its position block names the
  active node, **no node is left `[~]` at finalization**, and every `plan_node` tag in the
  audit log resolves to a node in the tree. A session resuming from `RUN_PLAN.md` alone can
  state the next action without re-deriving it from the accumulated artifacts.
- **Domain context is carried at every step:** every node in `RUN_PLAN.md` has a non-empty
  `domain:` line phrased in the declared domain's terms, retained even after the node
  collapses; Block 3 restates the domain alongside the position; and no admitted term's
  justification is generic — each names the process as it operates in the mechanism of §1A
  and is consistent with Block 1. Testable by reading any **single** node in isolation and
  asking what it is doing and within what mechanism: both must be answerable from that node.
- **Inner plan is bounded & generic:** completed subtrees are collapsed to one line with an
  audit pointer, observations are recorded as file paths rather than values, and the file
  therefore contains **no dataset values** — its length tracks the depth of the active
  path, not the number of steps taken. `RUN_PLAN_TEMPLATE.md` itself names no state, column,
  domain or constant, so it is reused unchanged on the next dataset.
- **Every unobserved state is accounted for:** each latent state in the final model is either
  **declared by the user in §1A** or **explicitly approved by the user** after being shown
  what it represents, which Phase-1 signatures the observed states could not explain, the
  supporting evidence where it exists — otherwise the kinetics and the reasoning, labelled —
  and what it couples to. **No unobserved state was added on the
  agent's own authority.** Where the user declined a proposal, the audit log and the final
  report state the resulting limitation explicitly.
- **Kinetics are reproduced:** the `DE_Results` overlay tracks every observed state and
  reproduces **every** Phase-1 signature — peaks, plateaus, lags, damping, equilibria —
  across all variables simultaneously, not merely in aggregate, and the **user accepts the fit
  as mechanistically sensible**. Per-state residuals showing no structured signal above the
  replicate-noise floor is the expected *consequence* of matching the kinetics, not the
  criterion itself. The finalized model is always the **best-fit (converged)
  parameterization** of its structure.
- **Audit trail is complete & override-able:** every term's justification is recorded and can
  be changed, with a re-run from that point.
- **Generalization:** the model extrapolates sensibly past the data window (no divergence or
  negative states) and its long-run behavior stays consistent with the connected / no-sink
  structure. **No data is withheld to test this** — the model is fit to every observation,
  and generalization is judged by kinetic fidelity and mechanistic soundness, not by a
  hold-out score.
- **Engine integrity:** `odeBLP_MAIN.py` is unmodified; all fitting goes through its public
  functions with correctly ordered `init_cond` / `obs_data` / `ODE_names`. The fit runs with
  the **resolved worker count** — the §1A value, or half the available cores by default
  — which is logged with the pass; **the default is never every core on the device**.

---

## 9. Open questions / decisions to revisit

*(All prior items resolved. Add new questions here as they arise.)*
