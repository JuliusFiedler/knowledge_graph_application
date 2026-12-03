# Representing negation: NOT scope vs. qualifier vs. negated twin relation

Discussion notes, 2026-12-03. Status: **kept as is for now** (NOT scope, decided 2026-11-13, `notes_application_checking.md` l276).

Related rules already in the notes:

- Qualifier rule (l179): a qualifier may only annotate or restrict its own triple; anything acting on other statements (quantifiers, negation) is a scope.
- Canonical form (l324): negation of a single statement is a NOT scope, unless a negated twin exists (e.g. a contrary property); then the twin.
- Duplicates to deprecate (l282): R61 `does not have property` vs. NOT scope.

## Two separate questions

- **FNL syntax:** a one-line `NOT 'a' 'r' 'b'` keyword is only shorthand. The parser can translate it into any of the representations below.
- **pyirk representation:** the actual decision. Candidates:
  - **(A)** NOT scope (current)
  - **(B)** a negation qualifier on the statement
  - **(C)** a negated twin relation, either generated automatically or written by hand (pyirk already has one: R61 `does not have property`)

## Comparison

| | (A) NOT scope | (B) negation qualifier | (C) negated twin relation |
|---|---|---|---|
| **What can be negated** | anything: AND, equations, quantifier scopes | single atoms only | single atoms only |
| **Readers that ignore it** | flattening exports turn the negative into a positive fact (RDF export without qualifiers, notes l280) | same problem, and worse: the edge sits exactly where the positive one would. The rule engine builds its graph "without regarding qualifiers" (`ruleengine.py:416`) | safe: an unknown relation just means nothing gets concluded |
| **Standard matchers (VF2, SPARQL, Datalog)** | the negative fact is a small subgraph (scope item + statement + R20 qualifier); matching it needs scope-aware or nested patterns | needs a custom edge comparison in every matcher | a plain edge, so they match it with no changes |
| **Three-valued lookup** | read the NOT scopes into an index (what `Facts.neg` does) | check the qualifier on every lookup | false iff the twin edge exists |
| **Detecting contradictions** | compare scope contents | compare qualifiers | simple: `s r o ∧ s ¬r o → ⊥` (notes l39) |
| **Number of equivalent forms** | one | one | two, unless the NOT scope is forbidden for twinned relations (the canonical-form problem, notes §14.2) |
| **Meaning of the twin** | nothing new | nothing new | each twin needs its own settings: types, R42 symmetry, inheritance (which runs the other way, see below) |
| **Fit with our own rules** | yes | **breaks the qualifier rule (l179)** | yes, it is the "twin" case of l324 |
| **Cost** | already done | parser, pyirk, every reader | relation count doubles if generated for all relations; deciding which relations get a twin |

On subgraph matching: (C) is the classical way to get three truth values out of standard tools. In answer set programming this is "classical negation" `-p`, kept apart from negation as failure `not p` (Gelfond & Lifschitz 1991). A Datalog engine like Nemo can then treat `¬r` as an ordinary predicate. With (A), the NOT scopes have to be compiled into such a form first.

## Assessment

- **(B):** ruled out. It combines the weaknesses of the other two: only single atoms, and dangerous for every reader that ignores qualifiers, including pyirk's rule engine and the RDF export. It also breaks the qualifier rule.
- **(A) or (C):** the real choice. (A) is the better format to write and store in; (C) is the better format to match against.

**Possible mix (not decided):**

- **Storage:** the NOT scope stays the only form in FNL and pyirk. A one-line `NOT` keyword can be added as FNL shorthand that the parser turns into a NOT scope.
- **Matching:** for matching and export, generate a derived negative-edge view from single-atom NOT scopes, e.g. twin triples in the RDF "facts graph" (notes l280) or a Datalog predicate. Generated, never written by hand.

This gives (C)'s matching advantages without two equivalent forms in the source. `Facts.neg` in `checker.py` is already a small version of it. R61 would then be a duplicate.

## Negation and inheritance

Negation inherits in the opposite direction to positive types:

- `s R4 c1` with `c1 R3 c0` implies `s R4 c0` (upward).
- `NOT (s R4 c0)` implies `NOT (s R4 c1)` for every subclass c1 (downward).

Any twin relation for types (C), or any derived negative view, has to follow this.

## Consequence for the checker (implemented 2026-12-03)

The type branch of `Facts._truth` used to return before `neg` was checked, so a negative type fact such as `NOT (psi R30 diffeomorphism)` in `given` was ignored. Now:

- a type atom is true if the class is among the (upward inherited) classes of the subject;
- otherwise it is false if a NOT in `given` excludes the class or one of its superclasses (downward inheritance, `Facts._negated_types`);
- otherwise unknown.

If both a positive and a negative type fact apply (a contradiction in `given`), the positive one wins; contradictions are not detected.

## References

- M. Gelfond, V. Lifschitz: Classical negation in logic programs and disjunctive databases. New Generation Computing 9, 1991. (From memory, not checked against the source.)
