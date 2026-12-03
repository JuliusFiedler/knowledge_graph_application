# Thesis application: applicability checking

Discussion notes, started 2026-11-06. Implemented: the bgac slice (§5) and a toy proof of concept for the easier way (§15).

**How to read the evidence:** *measured* = counted in the repo, using a quick parser, so approximate. *reported* = taken from a README or notes, not re-run. *expected* = a hypothesis, untested. No comparison against an LLM has been run yet.

## 1. What the thesis needs

An application showing that using the knowledge graph has at least some advantage over just asking and employing an LLM, despite its currently limited expressiveness and possible inconsistencies. Both of those can and will be worked on.

## 2. Priorities

| Priority | Topic | Status |
|---|---|---|
| **1** | Applicability checking, easier way: propositions on graph objects | Idea, first proof of concept |
| **1** | Applicability checking, harder way: propositions on ACKREP systems | Vertical slice exists (`bgac`) |
| **2** | KG-supported LLM (SPARQL pipeline) vs. regular LLM | Pipeline exists, no valid evaluation |
| Parked | Lean proofs | See §10 |

The harder way extends the easier one: same reading of propositions from the graph, but premises are computed instead of looked up.

## 3. Core idea

Given a formalized proposition and a concrete object, decide whether the proposition applies, and give the reason, the premise concerned and the textbook source.

Possible outcomes:

- **applies:** setting matches and all premises hold.
- **premise violated:** a premise is shown to be false. For a theorem (P ⇒ Q) nothing follows about the conclusion (denying the antecedent). For a definition or equivalence (P ⇔ Q) the conclusion is false.
- **undecided:** a premise cannot be decided from what is known.
- **out of scope:** the setting does not match the object.

Keeping these apart is required. bgac found that collapsing "undecided" into "violated" puts a false reason into the explanation (*reported*).

**Working scope: a decidable fragment.** The checker decides a premise from the graph alone if it consists of:

1. atoms over named concepts ("ψ has property injective", "F has differentiability class 1", "M ⊆ ℝⁿ");
2. AND combinations of such atoms;
3. NOT of an atom, decided only by an explicit negative fact (open world; for reasoning, `NOT(C1(g))` becomes a twin atom `notC1(g)` plus the constraint `C1(g) ∧ notC1(g) → ⊥`);
4. definitions as rules in both directions (premise atoms ⇒ name, name ⇒ each premise atom, and the contrapositive via twin atoms), over names only;
5. theorems as one-directional rules (premise atoms ⇒ assertion atoms);
6. simple order rules on literals (e.g. class 2 ⇒ class 1).

This is Datalog with stratified negation: Horn rules (A₁ ∧ … ∧ Aₙ → B) without function symbols. Lookup plus chaining always terminates and finds all consequences; pyirk's rule engine and the Nemo bridge fit. Outside the fragment the outcome is always "undecided": unnamed quantified formulas (e.g. a Lipschitz inequality written inline instead of the property), equations or inequalities about objects (need a CAS), disjunctions in assertions, existential assertions (Nemo's existential rules may not terminate). Practical consequence for formalizing: where the book writes a condition inline, refer to the defined concept if it means the same.

## 4. Easier way: propositions on graph objects

**Input:** an object in the graph described by declared properties, for example a vector field that is time-dependent and C¹ on an open set.

**Output:** for each proposition in a chosen subset, the outcome from §3, the deciding premise and the source passage.

**Why first:** it needs no CAS and no ACKREP. It tests whether propositions can be read and bound uniformly, which the harder way also depends on. It can also try simple chaining, where one proposition's assertion satisfies another's premise (for example C¹ → Lipschitz condition → Picard-Lindelöf; encoding not yet checked).

**Limitations**

- **Few properties:** 22 distinct properties, dominated by `open` (79 uses); `continuous` 2, `compact` 1, `convex` 1 (*measured*). Chapter 2 is mostly preliminaries, so the demonstration has limited control-theory relevance.
- **Realistic size:** about 10-15 propositions even after cleanup, not all 60.
- **Open world:** a property that is not declared is not false, and there are few explicit contraries (`closed` is not the opposite of `open`). The outcome will mostly be "applies" or "undecided". Real refutation arrives with the harder way.
- **Binding:** settings are long (about 14 statements per formal block, *measured*) and include dimensions, spaces and domains. Objects need a rich description, or most outcomes become "undecided".
- **Circularity risk:** the test objects are written by hand, so they must not be tailored to how the propositions happen to be encoded.
- **Equations:** premises containing equations are out of reach by property matching. They are reported as "undecided".

## 5. Harder way: propositions on ACKREP systems (`bgac`)

Takes one theorem (Röbenack Satz 4.38, exact input-state linearization) and evaluates it on ACKREP models. The engine reads setting and premises from the graph, binds them structurally, computes each premise with `symbtools`, and writes results back with provenance.

**Survey of 12 models (*reported*, not re-run):** 3 apply (including the inertia wheel pendulum), 6 refuted, 3 out of scope.

**Advantages over the easier way:** real system equations, computed premises, real refutation, new statements about a system rather than a lookup, and direct relevance to control engineering.

**Limitations**

- **One theorem:** the claim that the engine is generic is unproven. A second theorem is the cheapest real test.
- **stafo not connected:** the theorem is hand-written in `slice_module.py`, and chapter 4 is not formalized. Until the theorem comes through the pipeline, the demonstrator shows little about stafo (WP2).
- **Pattern library is hand-curated:** every premise type needs an executor. The README calls this the honest boundary: certificate checking, not general premise deciding.
- **Nominal parameters only:** results hold for the catalog's numeric values, not symbolically.
- **Generic-point check:** involutivity "in einer Umgebung" is decided at a generic point (recorded as a deviation).
- **No chaining yet,** and it needs a second theorem.
- **Catalog gaps:** no operating points, and incomplete `irk_data`.
- **Flagship case open:** the double crane is out of scope because Satz 4.38 is single-input.
- **Fame problem:** the refutations match the literature, so a good LLM may simply recall them.

## 6. Target claims

**Main claim (working version):** for applicability questions, the graph-based checker gives answers that are at least as correct as a strong LLM's, and more reliably:

1. **Sensitive to small changes:** changing one property or model term flips the verdict correctly.
2. **Exhaustive and repeatable:** the same answer every run, over every proposition in scope.
3. **Traceable:** each verdict names the premise and the textbook source.
4. **Honest when it cannot decide:** it reports "undecided" or "out of scope" rather than guessing.
5. **Candidate: measurable reach.** A linter classifies every premise as inside or outside the fragment (§3), giving "x % of the book's premises can be decided from the graph alone".

**Not claimed:**

- That the graph beats an LLM in general. For explanation and general knowledge the LLM is expected to win.
- That a passed check proves anything beyond the encoded premises.
- Certification value. `llm_complementarity.md` calls it the strongest argument, but it cannot be demonstrated with this graph.
- That every premise can be decided. Looking up premise facts in the finite graph and chaining them with Horn rules (the fragment in §3) always terminates. A premise about an infinite domain that is not stated as a fact, e.g. a Lipschitz inequality for all x ∈ ℝ, would require general first-order theorem proving, which is undecidable (Church/Turing 1936). The checker therefore reports such premises as "undecided" by design.

**Graph's own contribution** (to be defended, since `symbtools` does the computing):

- premises stored as data and traced to the book
- one engine across many theorems
- a shared vocabulary between textbook and system catalog
- correct out-of-scope and undecided outcomes

## 7. Comparison with an LLM

**The opponent must be strong.** All 142 snippets fit into a prompt, so the fair baseline is a top model with the chapter in context. For the harder way, it also gets a code tool: an LLM with sympy can compute involutivity too. Beating a weak model or an LLM without the book proves little.

**Arms**

- Easier way: LLM alone; LLM with the chapter; graph checker.
- Harder way: LLM with book passage and code tool; bgac.

**Test cases**

- **Minimal-change pairs:** cases that differ in one property or model term. These are the key test.
- **Modified models and less famous propositions:** famous results do not discriminate, because the LLM will get Picard-Lindelöf right.
- **Controls:** cases where the LLM is expected to do well.

**Measures, fixed in advance:** correctness, flip accuracy, wrong answers vs. "undecided", agreement over repeated runs, source correctness, and cost, including the effort of formalizing.

**Reference answers** must be independent of the system under test. Grading bgac against its own output, or using answers taken from the graph, is circular. Grade blind, ideally with a second person with control knowledge. Who does this is open.

**Cheap pilot before building anything**

- About 5 propositions and 4 objects with single-property variants, roughly 40 decisions.
- Work out the graph answers by hand from the FNL, then run the top model with the chapter 5 times each.
- Estimated effort: a day or two.
- **Stop criterion:** if the LLM is essentially always right and fully consistent, this application is the wrong one for the easier way.

A similar pilot for the harder way: bgac's models plus hand-modified variants. If the LLM matches bgac on correctness, on "out of scope" and "undecided", and on citations, the thesis needs another advantage or a smaller claim.

**Possible objections**

- *"A database or a script could do this."* True for plain lookup. Applicability has to show that the formal structure does the work.
- *"The LLM may be good enough."* With one chapter, the advantage may reduce to repeatability and traceability. That is still valid, but weaker.
- *"Formalizing was expensive."* The effort must be reported, including where it does not pay off at this size.
- *"Small sample."* One book and few theorems make this a careful case study, not a statistical result.

## 8. Formalization problems

### Heterogeneity (*measured*)

| Finding | Count | Consequence |
|---|---|---|
| Statement-like blocks | 86 | 59 "general statement", 21 if-then, 6 equivalence (one spelled `equivanlence`) |
| With a premise block | 40 | About 15 have premises free of equations |
| With a property in the setting | 42 | Conditions often sit in the setting, so a checker cannot read only the premise |
| With an equation in the setting | 46 | The setting mixes declarations and conditions |
| Same idea, different encoding | e.g. `linear` | Property (3), instance (4), relation (2). `time-dependent`: property (14), class (3) |

A property appearing in several sections (14 of 22 do) is not necessarily a problem: one theorem's assertion can be another's premise.

This hurts the claimed advantage directly. A deterministic query over inconsistent encodings misses things consistently and confidently.

### Logical reading

- **Quantifiers are mostly implicit.** In the Lipschitz definition, `L`, `x` and `x_hat` sit in the setting and the inequality in the premise. Read literally, one pair satisfying the inequality would make `f` Lipschitz, while the book says `∃L ∀x,x̂,t`. The intended meaning survives only in the source text.
- **Setting vs. premise has no fixed meaning** yet (TA 3 in `notes_thesis_topic_statement_checking.md`).
- **Implicit book context is lost:** "hinreichend glatt", "ohne Einschränkung im Ursprung", `M = ℝⁿ` for global statements.
- **Type checking is inactive.** `enable_consistency_checking` is not called in stafo. It stops at the first error, skips unknown argument types (leading to a misleading `WrongArgNumber`), and handles at most 3 arguments.

### Qualifiers

There is dissatisfaction with how qualifiers have been used; what exactly bothers most is still open (§12).

**Use (*measured*):** 19 lines in the FNL, 16 quantifiers and 3 `is valid on set`. Syntax has drifted (`univ_quant True`, `univ_quant.`), and one line carries a todo asking whether its quantifier makes sense. bgac adds `at_point`, `computed_by` and `justified_by`. Because use is rare, changing it now is cheap.

**Proposed distinction**

Changing the meaning is not the problem in itself; that is what most qualifiers are for (cf. Wikidata: a population figure is only correct together with its point in time). The problem is a qualifier that acts beyond its own triple.

- **Metadata:** `computed_by`, `justified_by`. If a reader ignores them, the statement is still true.
- **Restricting:** `at_point`, `is valid on set`. They change the meaning, but only of their own triple ("F satisfies a Lipschitz condition, on K"). Legitimate. Requirement: every qualifier relation is registered as metadata or restricting, and a consumer (or the middle layer) that does not understand a restricting qualifier must not use the bare triple as an unrestricted fact.
- **Operators on other statements:** `univ_quant`, `exis_quant`. Attached to a declaration, but meant to govern other statements (the equations in which the variable occurs). Their range is implicit, and order and nesting cannot be expressed: ∀x ∃y and ∃y ∀x produce the same triples.

**Candidate rule:** a qualifier may only annotate or restrict its own triple. Anything that acts on other statements (quantifiers, negation) is a scope: quantifiers become quantified scopes (pyirk has `universally_quantified()` / `existentially_quantified()`, unused in `kg_module.py`; whether the converter can reach them is unchecked), negation a `NOT` scope.

### Overhaul or targeted cleanup (open)

The formalizations are heterogeneous enough that they probably need a major overhaul. The alternative to doing all of it first:

1. Write a short normal form that bgac's engine and the graph-object checker both read, so there is only one dialect.
2. Add a linter to the converter and web check, so new formalizations cannot drift.
3. Migrate only the proof-of-concept propositions and record the effort.
4. Decide on the wider migration using that figure.

**Reasons for the targeted route:** the application defines what "normalized" has to mean, and the formalizations came largely from an LLM pipeline, so drift may recur without enforcement (whether it grew over time is unchecked). The drift itself is worth reporting as a real cost of LLM-built graphs.

## 9. Secondary topic: KG-supported LLM vs. regular LLM (SPARQL)

**Short answer:** plausible only for a narrow class of questions. Nothing has been run. Intended as a supporting result, not the main application.

| Opponent | Expected result | Value of a win |
|---|---|---|
| LLM alone | KG wins on book-specific questions | Low: "just use RAG" |
| LLM with RAG | KG likely wins on list and "no" questions | Good |
| LLM with the whole chapter | Closest race | Highest |

**Where the KG can win (*expected*)**

- **Multi-condition list questions:** "Which operators take a vector field and return a scalar field?", "Which statements assume an open domain?" This is the best candidate.
- **False-premise questions:** "Where does the book prove X?" An empty result means "not in the graph", which is not always "not in the book".
- **Checkable answers:** the query and result rows can be inspected and reproduced. This may be the most defensible advantage, even at equal accuracy.

Explanation and "why" questions likely go to the LLM and serve as a control.

**Weak spots in the current pipeline**

1. Question → SPARQL is still an LLM step. A wrong query returns clean rows or an empty result that reads as "no".
2. `process_sparql_result` writes the answer as prose, so the LLM's own knowledge can leak in. `notes_application_pipeline_design.md` rejected chat for this reason (D1). For the test, the answer should be the query and rows, or prose strictly limited to those rows.
3. Missing links and mixed encodings make list answers silently incomplete.
4. `EVAL_QUESTIONS` has 5 questions, and the expected answers look taken from the graph, so it cannot show an advantage.

**Pilot:** about 20 questions answered by hand from the book, not the graph: list and false-premise questions, plus lookups and explanations as controls. Run plain LLM, LLM with chapter (ideally RAG), and KG + LLM, several times each.

**Stop criterion:** if KG + LLM does not clearly win on list or false-premise questions, drop the claim.

**Useful side effect:** list questions may expose encoding problems early, and so inform the normal form.

## 10. Parked: Lean

Not needed for the thesis claim. If revisited, the interesting angle is reviewable formalization (domain experts can read FNL but mostly not Lean), not proving Lyapunov's theorem.

- **Already done, at least in part:** [Doll & Shames 2026](https://arxiv.org/abs/2607.19727) and [lyapunov-odes-lean](https://github.com/velvetmonkey/lyapunov-odes-lean) (AI-generated proofs, not peer reviewed). Both assume solutions exist or leave existence out.
- **Novelty is limited:** [M2F](https://arxiv.org/html/2602.17016) and [another 2026 paper](https://arxiv.org/pdf/2606.26525) already do textbook-scale formalization with source tracking or concept graphs (seen in search summaries only).
- **Prerequisites missing:** stability is not in `nl` (the Lyapunov material is in `anhang.lyx`), FNL cannot express nested quantifiers, pyirk's Lean adapter only imports statements, and Lean is not installed here.

Observations from `anhang.lyx`, which may be useful for formalizing it later:

- Class K is defined without continuity (line 528), unlike standard definitions. Probably harmless for the Lyapunov theorem (own proof sketch only).
- "Isolierte Ruhelage" looks unnecessary in the Lyapunov theorem (line 851).
- "Für eine beliebige Matrix Q" is ambiguous between "for all" and "for some" (line 1694).
- These are conventions or looseness. No actual error has been confirmed.

## 11. Rejected ideas and loose ends

**Rejected**

- **Use-before-definition audit** from snippet concept lists: 0 cases across 142 snippets (*measured*). Most likely the lists cannot show such cases, rather than the book being perfectly ordered.
- **`apply/` as the main evidence:** its 96.3 % precision shows the pipeline works, not that it beats an LLM. It has no baseline, and the graph mostly acts as a lookup. Adding a baseline with its grading tool remains a cheap option.

**To fix before citing**

- `notes_application_pipeline_design.md` reports 78 concepts and 34.6 % for the flow-box paper. The current `out_flowbox/inventory.md` (1 Oct) reports 62 and 45.2 %. The hand grading dates from August, so it describes an older run.
- `notes_thesis_topic_statement_checking.md` reports 2 `uq_instance_of` and 4 `exis_quant`. The FNL has 12 `univ_quant` and 4 `exis_quant` qualifiers, not all necessarily on setting variables. Recheck the count. (Moot: all 16 migrated, §14.3.)

**Repo issues noticed**

- stafo's `requirements.txt` does not list pyirk.
- `irkpackage.toml` names a `main_module` that is not in the repo root.
- `CLAUDE.md` does not mention `apply/` or `web/`.
- `ocse/control_theory1.py` has an uncommitted change.

## 12. Open questions

1. What bothers most about qualifiers: changed meaning, difficulty querying, inconsistent use, or qualifiers as such?
2. How much FNL to reformalize before the proof of concept: only 10-15 propositions, one section, all 142 snippets, or rethink FNL first?
3. Who grades the comparison, and can a second person with control knowledge be found?
4. Which 10-15 propositions and which objects form the easier way's test set?
5. Which second theorem tests bgac's genericity? Candidates: Korollar 4.41, or a link to differential flatness.
6. Does a multi-input theorem for the double crane exist in ch. 5, or does the flagship example change?

## 13. Possible next steps

1. Run the pilot from §7 by hand. Do this first, since it can rule the application out cheaply.
2. Write the normal form and qualifier rule, then a linter.
3. Build the graph-object checker on the migrated subset, reusing bgac's engine if its setting binding fits (unchecked). Started: toy checker, own code, bgac not reused (§15).
4. Extend bgac: second theorem, then a theorem coming through the stafo pipeline.
5. Run the full comparison, with the SPARQL pilot alongside.

## 14. pyirk prerequisites

Decided 2026-11-13: negation and quantifiers become scopes (`NOT`, `FORALL`/`EXISTS` with a mandatory `where` part); examples get their own environment (scopes `given` and `claimed`; derived facts only in pyirk). Before the FNL template, stafo parser, tests and existing FNL are changed, pyirk needs:

1. **Quantifier scopes with binding and `where`** (design in §14.1). Currently the quantified scope has no condition/body separation (`add_condition_statement` is plain `new_rel`; the CONDITION subscope was removed, see the TODO in test `c07b`).
2. **Middle layer.** One module with the scope semantics (e.g. `is_asserted(stm)`, `formula_of(scope)`), so that consumers do not each reimplement it.
3. **Scope-aware RDF export.** `sparql_agent.py:301` calls `create_rdf_triples()` without qualifiers: every scoped triple (premises, NOT, quantifier bodies) is exported as a plain triple and R20 `has defining scope` is lost. The SPARQL agent therefore cannot tell a premise from a fact (*measured* by reading the code, not by a query). Proposal: a facts graph (asserted triples only, default for the agent) plus a full graph with scopes. Nested SPARQL over the full graph is acceptable for now.
4. **Rule engine check.** Rules do not write onto items inside scopes (`ruleengine.py:781`). Unchecked: whether rule premises match triples inside scopes, which would derive conclusions from hypotheticals.
5. **Deprecate duplicates:** qualifiers `univ_quant`/`exis_quant`, relations R44/R66; R61 `does not have property` vs. NOT scope (one form in the normal form).

Also found: the generated Lipschitz definition renders `<=` as `<` (`output.py`, from `formalized_statements_nl.md:3654`), and lacks `M` and `I`.

### 14.1 Quantifier scope design (decided 2026-11-13)

```python
with cm.universally_quantified() as cm_all:
    with cm_all.where() as cond:
        cond.new_var(x=p.instance_of(ma.I7151["vector"]))    # binding + type
        cond.new_rel(cond.x, p.R15["is element of"], cm.M)   # further conditions
    cm_all.new_math_relation(...)                            # body
```

- **Semantics:** ∀V (W ⇒ B), ∃V (W ∧ B); V = variables defined in `where`, W = rest of `where`, B = everything in the quantifier scope outside `where` (several statements joined by AND, nested scopes allowed).
- **D1 binding:** variables are created with `new_var` (not as arguments of the quantifier call), inside the `where` scope. A variable is bound by the quantifier whose `where` scope defines it (R20 points to the `where` scope). Variables stay outside the setting.
- **D2 `where`:** mandatory in pyirk and FNL, exactly one per quantifier, never empty (holds at least the binding). FNL `where` maps 1:1 to pyirk `where`.
- **D3 content of `where`:** atoms, AND, OR, NOT; no quantifiers (enforced in pyirk by `WhereSubScopeCM`). Reason (corrected 2026-11-17): fewer equivalent encodings, so queries need to know fewer forms (§14.2), and `where` stays a simple matchable guard. It does **not** keep the logic decidable: a condition containing ∀ is still expressible via the OR form (§14.2), which is equivalent and equally non-Horn.
- **D4 position:** quantifiers in premise and assertion, not in the setting (setting variables are free). ∃ in the premise is a condition (pattern); ∃ in the assertion introduces a new object (existential rule, outside the reasoning fragment of §3). An empty body is allowed (for ∃ `where` and body are both conjunctive).
- **D5 names:** variable names are unique per proposition (`_new_var` stores them on the proposition item, `self.item.__dict__`); sibling quantifiers cannot both bind `x`. Kept as a documented limitation.
- **D6 uniqueness:** "there exists exactly one" stays the property `unique` for now; a separate `EXISTS_UNIQUE` only when a check needs it.

**Further pyirk findings (code reading):**

- A variable needs its type at creation (`new_var(x=p.instance_of(...))`), so binding and type cannot be separated; with D1 both sit in `where`.
- `NOT()` calls `check_scope_type(forbidden="AND")` (`_builtin/scopes.py:514`), apparently copied from `AND()`: NOT inside an explicit AND scope is forbidden. Probably a bug.
- **Variable access, tested** (scratch test with an AND subscope as stand-in for `where`, which does not exist yet): a variable created in the subscope is reachable from the body via `cond.x`, `cm_all.x`, the outer `cm.x` and the proposition item `I.x`; all four are the same object. Its R20 points to the subscope, the body statement's R20 to the quantifier scope, as intended. Reason: `ScopingCM.__getattr__` falls back to the proposition item, the same mechanism as D5. Consequence: pyirk does not stop a bound variable from being used outside its quantifier (e.g. in the premise next to the quantifier); this needs a check in the linter or middle layer.
- `ScopingCM.__getattr__` (`_builtin/scopes.py:176`) reads `self.dict__[name]` (typo); the branch is dead because `__getattr__` only runs when normal lookup fails.

### 14.2 Canonical forms (started 2026-11-17)

**Problem:** the same logical content can be formalized in several equivalent ways (e.g. `!=` vs. `NOT { == }`, quantifier in the condition vs. OR form). A query has to cover every form that occurs, and from the graph alone it is impossible to know which one was used. Full canonicalization is impossible (equivalence of first-order formulas is undecidable), so the goal is one fixed form per *recurring pattern*.

**Approach:** (1) a catalog of canonical forms, used in the FNL prompt templates and later checked by a linter; (2) parked: mechanical normalization (e.g. negation normal form) in the middle layer, once queries are written.

**Catalog**

| Pattern | Canonical form |
|---|---|
| Set definition $s = \{x \in X : P(x)\}$ | Two inclusions, both in the **premise**; the defined name (`'op'(..) == 's'`) in the assertion. ⊆: `FORALL x` (where x ∈ s), body P(x). ⊇: `FORALL x` (where x ∈ X), body `x ∈ s`. If P(x) is existential, the ⊇ direction is `FORALL` (where premise of the witness) with `EXISTS` (element of s) in the body, as in `span`. |
| Condition containing a quantifier ("if ∀y: Q(x,y) then A(x)") | OR form, since `where` may not contain a quantifier (D3): `FORALL x` (where x ∈ X), body `OR { A(x); EXISTS y (where y ∈ Y): ¬Q(x,y) }`. Example: annihilator. |
| Not equal | `!=` in the equation, never `NOT { == }`. |
| Negation of a single statement | NOT scope, unless a negated twin exists (e.g. a contrary property); then the twin. |
| Bijection-type "and vice versa" | Two `FORALL`/`EXISTS` blocks, one per direction (example: isomorphism, snippet 43). |
| Bound variables | Never in the setting; names unique per proposition (D5), second direction uses suffix `2` (`x2`, `y2`). Names with digits **must be quoted** in equations (see below). |
| Differential equation (convention, 2026-11-17) | An equation that is an instance of `differential equation` stands for the ODE as a whole; its time variable `t` is the ODE's independent variable, declared in the setting **without** a quantifier. The implicit ∀t is carried by the class, not visible in the graph. A real ∀t claim outside the ODE (e.g. `phi(t) == p` for all t) gets its own `FORALL 't2'`. Open (normal-form item, option B): separate the ODE object from "φ solves it" (ODE related to F by its own relation, solution as `FORALL 't'`); touches all ~10 ODE snippets. |

**Converter pitfalls found during the migration (open):**

- Unquoted names with digits are silently mis-rendered: `x2` becomes `2 * x` (no warning). Quoting (`'x2'`) fixes it. Checked: no existing FNL equation is affected.
- sympy treats all symbols as commutative and reorders products: `'A' * 'x2'` is rendered as `x2 * A`. Pre-existing, e.g. `F(x,t) == x * A(t)` (linear vector field) and `x * expm(A t)`. Wrong for matrices; a fix needs non-commutative symbols in the converter.
- Rational numbers (`1/3`) cannot be rendered; the equation silently falls back.

### 14.3 FNL migration and parser enforcement (2026-11-17)

- **Migration done:** all 16 legacy qualifiers in `formalized_statements_nl.md` are rewritten (0 `univ_quant`/`exis_quant` left), using three rules: (R1) a qualifier on a setting variable is dropped, since setting variables are implicitly ∀; (R2) `exis_quant` → `EXISTS`; (R3) `univ_quant` on a condition → `FORALL` with `where`. Larger rewrites: uniqueness of solutions (the IVP moved into the setting; ∀ over competing solutions and their intervals in the premise), `bijective` l5536 (assertion `FORALL y ∈ N: EXISTS x ∈ M: psi(x) == y`; uniqueness not expressed, D6).
- **Parser (stafo `statement_to_kg.py`):** a `univ_quant`/`exis_quant` qualifier now raises a `ParserError`, and so does `FORALL`/`EXISTS` in the setting (D4). New test data `statements24`/`statements25`; `test_q01` rewritten without legacy qualifiers. Suite: 160 passed, `test_s01` fails as before (missing embeddings CSV); SPARQL agent tests not run (Ollama returns 402).
- **Silent drop fixed:** the relation lookup required a quoted object, so statements with a literal object (`'psi' 'has differentiability class' 1`) were silently dropped. The regex now accepts literals.
- **Prompt templates** (`prompt01`, `prompt01_german`, `prompt04`): a "Canonical forms" block with the catalog of §14.2.
- **Still open:** OCSE uses the legacy forms in 33 places (`math1.py`, `control_theory1.py`); the deprecation filter in stafo's `pyproject.toml` stays until they are migrated.
- **Manually added fact:** `'set of real numbers' has the property 'open'`, marked as not from the book.

## 15. Proof of concept: toy checker (2026-11-17)

**Goal:** a minimal end-to-end run of §4 with one hand-written object and two definitions. ψ(x) = x³ on ℝ (`toy_object_cube.md`). S1 = definition of `bijective` should apply; S2 = definition of `diffeomorphism` should have a violated premise, so ψ is not a diffeomorphism.

**Files:** `config.py` (paths, URIs), `core.py` (converts FNL and toy with stafo into `build/`, loads both modules), `checker.py`, `main.py`.

**Example environment:** scope `given` (hand-written facts, the only object-specific input) and scope `claimed` (reference answers, read only for the comparison). The toy deliberately does not declare ψ `bijective`; the fact that decides S2, `NOT (psi_inv has differentiability class 1)`, is written by hand, not computed.

**Checker (narrower than the fragment in §3):**

- **Facts:** statements in `given` plus unscoped statements of global entities (scoped statements are hypotheses, not facts). Open world: true / false / unknown. Types (R4/R30) are checked via the superclass closure; since 2026-12-03 they can also be false, through a NOT in `given` that excludes the class or one of its superclasses (`docs/negation_representation.md`).
- **Decidable:** atoms and NOT of a single atom. Everything else (equations, quantifier scopes) counts as outside the fragment.
- **Binding:** every type-compatible assignment of the setting variables to objects of the example (itertools product).
- **Verdicts:** applies / premise violated / undecided / out of scope (§3). A definition is read as an equivalence: if the premise is false, the assertion is negated, but only for assertions consisting of a single atom.
- **No chaining:** derived facts are not fed back.

**Result:**

| Proposition | Binding | Verdict | Derived |
|---|---|---|---|
| bijective l1623 | f = psi | applies | psi has property bijective |
| bijective l5536 | psi = psi | applies | psi has property bijective (+1 assertion scope outside the fragment) |
| bijective l1623, l5536 | f / psi = psi_inv | undecided | — (psi_inv injective/surjective not stated) |
| diffeomorphism l5602 | psi, psi_inv | premise violated | NOT (psi is secondary instance of diffeomorphism) |

Both claims are confirmed (three confirmations, since `bijective` is defined twice in the FNL, l1623 and l5536; the duplicate is itself a heterogeneity finding).

**Limitations:**

- The deciding fact is input, not computed. In this toy the work lies in writing `given`, not in the check.
- No chaining: in S2, `psi bijective` stays unknown although S1 derives it. The verdict comes from the violated C¹ premise alone.
- Open-world noise: every type-compatible binding is reported (here the psi_inv bindings as "undecided").
- The source text is not in the graph (only a comment in the FNL), so a verdict cannot cite it yet.
- Only the two target propositions were run; `checker.py` has no tests.

**Next options (open):** (a) run all propositions against the toy (shows noise and false positives); (b) chaining as a fixpoint; (c) tests for `checker.py`; (d) source text in the graph.
