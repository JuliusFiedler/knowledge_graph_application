# Subgraph matching in the toy checker vs. state of the art

Research notes, 2026-12-03. Concerns the binding step of `checker.py` (`_candidates`, `check`).

## Short answer

The matching was implemented by hand because for a toy with 6 objects it was a few lines. It was not a researched decision. There are good reasons why an off-the-shelf matcher does not fit directly, but the search part of the current code is naive and should be replaced if the checker grows.

## What problem the checker solves

Finding the bindings is **conjunctive query evaluation**: find an assignment of the variables such that all setting atoms hold. In graph terms it is a **subgraph homomorphism** search, NP-complete in general (Chandra & Merlin 1977).

The current code generates every combination of candidates and then tests each one. The only optimisation is the type filter on candidates; there is no pruning and no clever order of evaluation.

## Existing options, including some already in our stack

| Option | What it is | Already available? |
|---|---|---|
| **pyirk rule engine** | Rules with the same setting/premise/assertion structure as our propositions; matching with networkx VF2 (`MultiDiGraphMatcher`, `ruleengine.py:1007`) | yes |
| **SPARQL** | pyirk exports to RDF (`rdfstack.py`); a SPARQL query is exactly a conjunctive query | yes (rdflib; the stafo SPARQL pipeline) |
| **Datalog** | Nemo via `pyirk/nemobridge`; chaining comes for free (fixpoint) | partly (needs the `nmo` binary) |
| Subgraph isomorphism solvers | VF2 (Cordella et al. 2004), VF2++ (Jüttner & Madarasi 2018), Glasgow Subgraph Solver | networkx has VF2/VF2++ |
| Join algorithms | worst-case optimal joins (Leapfrog Triejoin, Veldhuizen 2014), as used in modern RDF stores | no |

## Why none of them fits directly

These differences in meaning are the real argument for having our own layer.

1. **Three truth values (open world).** All these tools answer only "match" or "no match". Negation is handled as "not provable = false": `FILTER NOT EXISTS` in SPARQL, negation as failure in Datalog. We need true, false and unknown, and the difference between "violated" and "unknown" is the core of §3 of `notes_application_checking.md`. We also need partial matches to explain an "unknown".
2. **Several variables may share one value (homomorphism, not isomorphism).** VF2 and the other subgraph isomorphism solvers require different variables to map to different nodes. Our match needs M:=ℝ and N:=ℝ at the same time. VF2 would miss exactly this binding, unless you merge nodes or use a homomorphism variant. SPARQL does allow repeated values, so it fits here.
3. **Facts vs. hypotheses (scopes).**
   - pyirk's rule engine builds its graph without items created inside scopes (`ruleengine.py:422`, "prevent items created inside scopes"). psi and psi_inv are created in the `given` scope, so as far as that code reads, they would not even be nodes.
   - The RDF export without qualifiers (the default `add_qualifiers=False`) flattens all statements. The premise atoms of *other* propositions would then look like facts. The `is_scoped` filter in `checker.py` exists for exactly this reason.
4. **Built-in reasoning.** Superclasses (R3), R30 types and symmetry (R42) would have to be added as extra inference rules (RDFS-style or Datalog).
5. **Explanations.** The report should name the deciding atom and say which atoms are unknown. A matcher just returns bindings.

**A1:** the statements about the rule engine and the RDF export come from reading `ruleengine.py:414-447` and `rdfstack.py:81`. Neither has been tried on the toy.

## Limitations of the custom setup

**Search, which an existing algorithm would solve:**
- The number of combinations to try is the product of the candidate counts. That's fine at 4; with a realistic example (ACKREP models with dozens of objects, settings with 4–8 variables) it explodes.
- It does not bind atom by atom with early pruning, as VF2 or a backtracking join would. A false setting atom only takes effect after a combination has been fully built.

**What we read, which is our own design:**
- **Ignored setting scopes:** NOT or quantifier scopes inside the setting are silently ignored, because only the setting's direct atoms are read.
- **Limited negation:** only NOT scopes with exactly one atom are handled. Equations, quantifiers and nested scopes all count as unknown.
- **No chaining:** results are not fed back, so `bijective` stays unknown inside S2.
- **Small candidate pool:** only objects that appear in `given` can be candidates. A graph entity that is reachable but never mentioned there can never be bound.
- **Literals:** values like `1` only match when they are exactly equal, so "C² implies C¹" is not understood. That is why the toy reads 'has differentiability class' as a lower bound only in a comment.
- **Hidden ties:** only one partial binding is kept; equally good alternatives are not reported.
- **No tests.**

## Recommendation

Keep our own layer for the three-valued logic and the explanations, because that is where the contribution is. Replace only the search.

Options for the search (Q65, open):

- (a) A backtracking search inside the checker: bind atom by atom, stop early on a false atom. About 30 lines, no new dependency, and the three-valued logic stays intact. Recommended.
- (b) Translate the setting into SPARQL over the RDF export with qualifiers. This gives homomorphism matching and a mature engine, but the scope filter and the three-valued evaluation of the premise would have to be rebuilt around it.
- (c) Datalog via Nemo. This also brings chaining, but it is the biggest step, and Nemo's negation is "not provable", not our three-valued negation.
- (d) Leave it for now and note it in the thesis as a known limitation. The toy does not need anything faster.

For the thesis: present the matching as a standard problem with the citations above. The new part is the open-world reading of applicability, not the matching.

## References

- A. K. Chandra, P. M. Merlin: Optimal implementation of conjunctive queries in relational data bases. STOC 1977.
- L. P. Cordella, P. Foggia, C. Sansone, M. Vento: A (sub)graph isomorphism algorithm for matching large graphs. IEEE TPAMI 26(10), 2004.
- A. Jüttner, P. Madarasi: VF2++ — an improved subgraph isomorphism algorithm. Discrete Applied Mathematics 242, 2018.
- C. McCreesh, P. Prosser, J. Trimble: The Glasgow Subgraph Solver. ICGT 2020.
- T. L. Veldhuizen: Leapfrog Triejoin: a simple, worst-case optimal join algorithm. ICDT 2014.
- A. Ivliev et al.: Nemo: a scalable and versatile Datalog engine. Datalog 2.0, 2022 (later versions 2024).

The references are from memory and have not been checked against the sources.
