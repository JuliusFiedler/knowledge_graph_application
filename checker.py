"""
Applicability check: does a proposition (setting, premise, assertion) apply to the objects of an example?

Decidable fragment only (notes §3): atoms (subject, relation, object) and NOT scopes containing a single atom.
Open world: a fact that is not stated is unknown, not false. Everything outside the fragment (equations, quantifier
scopes, nested scopes) is reported as unknown. The checker reads only the 'given' scope of the example; 'claimed' is
compared afterwards (see `compare_with_claimed`) and never used as input.

Overview:
    Facts                 what is known about the example (given scope + unscoped facts of global entities)
    Proposition.read      split a proposition item into setting / premise / assertion atoms
    check                 bind the setting variables to example objects, then evaluate the premise
    compare_with_claimed  compare the derived atoms with the reference answers of the example
"""

import itertools
from dataclasses import dataclass, field
from enum import Enum

import pyirk as p

# relation keys used below: R3 is subclass of, R4 is instance of, R20 has defining scope, R30 is secondary instance of
R3, R4, R20, R30 = "R3", "R4", "R20", "R30"
TYPE_RELATIONS = (R4, R30)


class Truth(Enum):
    """three-valued truth of a single atom (open world)"""

    TRUE = "true"
    FALSE = "false"
    UNKNOWN = "unknown"


class Verdict(Enum):
    """outcome of a proposition for one binding (notes §3)"""

    APPLIES = "applies"  # setting and premise hold
    PREMISE_VIOLATED = "premise violated"  # a premise atom is false
    UNDECIDED = "undecided"  # something is unknown, nothing is false
    OUT_OF_SCOPE = "out of scope"  # no binding of the setting is possible


# ----------------------------------------------------------------------------------------------------------------------
# helpers: atoms are (subject, relation, object) tuples taken from pyirk statements
# ----------------------------------------------------------------------------------------------------------------------


def label(x) -> str:
    """readable name of an entity or a literal"""
    return x.R1.value if isinstance(x, p.Entity) else repr(x)


def atom_str(atom, binding: dict = None) -> str:
    """readable atom; variables are replaced by their bound object if a binding is given"""
    binding = binding or {}
    s, r, o = atom
    return f"{label(binding.get(s, s))} '{label(r)}' {label(binding.get(o, o))}"


def is_scoped(stm) -> bool:
    """True if the statement belongs to a scope (setting, premise, ...), i.e. it is not an asserted fact"""
    # pyirk marks statements made inside a scope with the qualifier R20 'has defining scope'
    return any(q.relation.short_key == R20 for q in stm.qualifiers)


def atoms_of_scope(scope) -> list:
    """atoms made directly in this scope (not in its subscopes)"""
    return [stm.relation_tuple for stm in scope.get_statements_for_scope()]


def type_atoms(items) -> list:
    """R4 statements of variables (they are not part of `get_statements_for_scope`)"""
    # `new_var` stores the type of a variable as an R4 statement of the item itself, outside the scope's statement
    # list, so the types have to be collected separately
    atoms = []
    for it in items:
        for stm in it.get_relations(R4):
            _, rel, cls = stm.relation_tuple
            atoms.append((it, rel, cls))
    return atoms


def single_not_atom(scope):
    """the atom of a NOT scope that contains exactly one atom and nothing else; None for every other scope"""
    # this is the only kind of subscope inside the decidable fragment
    atoms = atoms_of_scope(scope)
    if scope.R64__has_scope_type == "NOT" and len(atoms) == 1 and not scope.get_subscopes():
        return atoms[0]
    return None


def negate(t: Truth) -> Truth:
    """three-valued NOT: true <-> false, unknown stays unknown"""
    return {Truth.TRUE: Truth.FALSE, Truth.FALSE: Truth.TRUE}.get(t, Truth.UNKNOWN)


def _ref(x):
    """comparable reference of an atom part: the uri of an entity, the value of a literal"""
    return x.uri if isinstance(x, p.Entity) else x


def _key(atom) -> tuple:
    """hashable version of an atom (entities by uri, literals by value) for set lookups"""
    # entity objects are not used directly: the same entity can show up as different Python objects
    return tuple(_ref(x) for x in atom)


def _unscoped_objects(entity, rel_key: str) -> list:
    """objects of the asserted (unscoped) statements `entity rel_key ?`"""
    return [stm.relation_tuple[2] for stm in entity.get_relations(rel_key) if not is_scoped(stm)]


def superclasses(cls) -> set:
    """uris of cls and all its (transitive) superclasses via R3"""
    # depth-first walk up the R3 'is subclass of' edges; `res` doubles as the visited set (protects against cycles)
    res, todo = set(), [cls]
    while todo:
        c = todo.pop()
        if c.uri in res:
            continue
        res.add(c.uri)
        todo.extend(_unscoped_objects(c, R3))
    return res


# ----------------------------------------------------------------------------------------------------------------------
# facts about the example
# ----------------------------------------------------------------------------------------------------------------------


class Facts:
    """facts about the objects of an example: its 'given' scope plus unscoped facts of global entities"""

    def __init__(self, example):
        given = example.get_subscope("given")

        # objects of the example (psi, psi_inv, ...), created with new_var in 'given'
        self.local = list(given.get_items_for_scope())

        # positive facts: atoms written directly in 'given' and the types of the local objects
        given_atoms = atoms_of_scope(given)
        self.pos = {_key(a) for a in given_atoms + type_atoms(self.local)}

        # negative facts: NOT scopes with a single atom (the only source of FALSE in the whole checker);
        # all other subscopes (quantifiers with equations, larger NOTs) are outside the fragment and only kept for
        # inspection
        self.neg = set()
        self.ignored = []
        for sc in given.get_subscopes():
            atom = single_not_atom(sc)
            if atom is not None:
                self.neg.add(_key(atom))
            else:
                self.ignored.append(sc)

        # pool of objects the setting variables may be bound to: the local objects plus every item that appears as
        # object in 'given' (e.g. 'set of real numbers'); dict by uri to drop duplicates while keeping the order
        referenced = [o for (_, _, o) in given_atoms if isinstance(o, p.Item)]
        self.universe = list({e.uri: e for e in self.local + referenced}.values())

    def _types(self, entity) -> set:
        """uris of all classes of entity (R4, R30 and their R3 superclasses)"""
        type_rel_uris = (p.R4.uri, p.R30.uri)
        if entity in self.local:
            # local objects: their types are part of the example, i.e. stored in `pos`
            classes = []
            for s, r, o in self.pos:
                if s == entity.uri and r in type_rel_uris:
                    classes.append(p.ds.get_entity_by_uri(o))
        else:
            # global entities: their types are asserted statements in the graph
            classes = _unscoped_objects(entity, R4) + _unscoped_objects(entity, R30)

        # an instance of a class is also an instance of all its superclasses
        res = set()
        for c in classes:
            res |= superclasses(c)
        return res

    def _negated_types(self, entity) -> set:
        """uris of the classes entity is explicitly not an instance of (single-atom NOT scopes in 'given')"""
        # only the example can state negative types: the graph itself has no unscoped negative facts
        type_rel_uris = (p.R4.uri, p.R30.uri)
        return {o for (s, r, o) in self.neg if s == entity.uri and r in type_rel_uris}

    def truth(self, s, r, o) -> Truth:
        """truth of the (already bound) atom `s r o`"""
        t = self._truth(s, r, o)
        # symmetrical relations (R42): `s r o` is also decided by `o r s`
        # (e.g. 'psi_inv has inverse mapping psi' follows from the stated 'psi has inverse mapping psi_inv')
        if t == Truth.UNKNOWN and r.R42__is_symmetrical:
            t = self._truth(o, r, s)
        return t

    def _truth(self, s, r, o) -> Truth:
        """truth of `s r o` as stated (without symmetry)"""
        # a literal subject (e.g. after symmetry swapped a number into the subject position) has no statements
        if not isinstance(s, p.Entity):
            return Truth.UNKNOWN

        # type atoms: true if o is a class or superclass of s (inheritance upward)
        if r.short_key in TYPE_RELATIONS:
            if o.uri in self._types(s):
                return Truth.TRUE
            # false if a NOT in 'given' excludes o or a superclass of o: NOT (s R4 c0) with c1 R3 c0 also means
            # NOT (s R4 c1) (inheritance downward); R4 and R30 are treated alike, as in `_types`
            if self._negated_types(s) & superclasses(o):
                return Truth.FALSE
            return Truth.UNKNOWN

        # facts of the example: exact lookup of the whole triple (subject, relation and object must all match)
        key = _key((s, r, o))
        if key in self.pos:
            return Truth.TRUE
        if key in self.neg:
            return Truth.FALSE

        # global entities (e.g. 'set of real numbers'): look up asserted facts in the graph, never scoped ones
        # (a statement inside some premise is a hypothesis, not a fact)
        if s not in self.local:
            known_objects = {_ref(x) for x in _unscoped_objects(s, r.short_key)}
            if _ref(o) in known_objects:
                return Truth.TRUE

        # open world: not stated means unknown, not false
        return Truth.UNKNOWN


# ----------------------------------------------------------------------------------------------------------------------
# propositions
# ----------------------------------------------------------------------------------------------------------------------


@dataclass
class Proposition:
    """a proposition item split into the parts the checker needs"""

    item: p.Item
    variables: list  # setting variables, to be bound to example objects
    setting: list  # atoms (including the R4 types of the variables)
    premise: list  # atoms
    premise_other: list  # premise subscopes: ("NOT", atom) or (scope, None) outside the fragment
    assertion: list  # atoms
    assertion_other: list  # assertion subscopes (not evaluated)
    is_definition: bool  # definitions are equivalences: premise false => assertion false

    @classmethod
    def read(cls, item):
        setting = item.get_subscope("setting")
        premise = item.get_subscope("premise")
        assertion = item.get_subscope("assertion")

        # the variables of a proposition are the items created in its setting (M, N, psi, ...)
        variables = list(setting.get_items_for_scope())

        # premise subscopes: a NOT with a single atom can be evaluated, everything else is outside the fragment
        premise_other = []
        for sc in premise.get_subscopes():
            atom = single_not_atom(sc)
            if atom is not None:
                premise_other.append(("NOT", atom))
            else:
                premise_other.append((sc, None))

        # note: subscopes of the setting are not read at all (known gap, see docs/subgraph_matching_research.md)
        return cls(
            item=item,
            variables=variables,
            setting=atoms_of_scope(setting) + type_atoms(variables),
            premise=atoms_of_scope(premise),
            premise_other=premise_other,
            assertion=atoms_of_scope(assertion),
            assertion_other=list(assertion.get_subscopes()),
            is_definition=p.is_instance_of(item, p.I20["mathematical definition"], strict=False),
        )


@dataclass
class Result:
    """outcome of one proposition for one binding"""

    proposition: Proposition
    verdict: Verdict
    binding: dict = field(default_factory=dict)  # setting variable -> example object
    evaluated: list = field(default_factory=list)  # (part, atom_str, Truth), for the report
    conclusion: str = ""  # readable consequence (assertion, or its negation for a violated definition)
    derived: list = field(default_factory=list)  # (bound atom, positive: bool), only single atoms


# ----------------------------------------------------------------------------------------------------------------------
# the check
# ----------------------------------------------------------------------------------------------------------------------


def _bind(atom, binding):
    """replace the variables in an atom by their bound objects"""
    # relations are never variables, and parts that are not variables (constants, literals) stay as they are
    s, r, o = atom
    return binding.get(s, s), r, binding.get(o, o)


def _candidates(var, prop: Proposition, facts: Facts) -> list:
    """example objects that have all types (R4 or R30) the setting requires for var"""
    # the classes the setting requires for this variable, e.g. 'psi is instance of general function'
    # meaning what classes do have to appear in the given scope to have a chance for matching
    required = [cls for (s, r, cls) in prop.setting if s is var and r.short_key in TYPE_RELATIONS]

    # cheap pre-filter before the combinations are built: keep only objects that have every required type.
    # passing R4 is enough: `truth` treats R4 and R30 alike (classes of both kinds plus R3 superclasses)
    cands = []
    for obj in facts.universe:
        if all(facts.truth(obj, p.R4, cls) == Truth.TRUE for cls in required):
            cands.append(obj)
    return cands


def check(prop: Proposition, facts: Facts) -> list[Result]:
    """return one Result per binding whose setting is fully satisfied; otherwise a single Result"""
    # 1. binding: try every combination of type-compatible candidates for the setting variables.
    #    Several variables may get the same object (M := R and N := R), so this is a product, not a permutation.
    cands = [_candidates(v, prop, facts) for v in prop.variables]
    matched = []  # bindings under which every setting atom is true
    best_partial = None  # (number of unknown setting atoms, binding), only used if nothing matches fully
    for combo in itertools.product(*cands):
        binding = dict(zip(prop.variables, combo))
        truths = [facts.truth(*_bind(a, binding)) for a in prop.setting]

        if Truth.FALSE in truths:
            # a false setting atom: this binding does not fit at all
            continue
        n_unknown = truths.count(Truth.UNKNOWN)
        if n_unknown == 0:
            matched.append(binding)
        elif best_partial is None or n_unknown < best_partial[0]:
            # might fit, but some setting facts are missing; keep the one closest to a full match for the report
            best_partial = (n_unknown, binding)

    # 2a. no fully matching binding: out of scope (nothing fits) or undecided (only partial fits)
    if not matched:
        if best_partial is None:
            return [Result(prop, Verdict.OUT_OF_SCOPE)]
        return [_undecided_setting(prop, facts, best_partial[1])]

    # 2b. evaluate the premise for every fully matching binding (one Result each)
    return [_evaluate_premise(prop, facts, b) for b in matched]


def _undecided_setting(prop: Proposition, facts: Facts, binding: dict) -> Result:
    """Result for a partial binding: lists the setting atoms that are not known to be true (= the missing facts)"""
    res = Result(prop, Verdict.UNDECIDED, binding)
    for a in prop.setting:
        t = facts.truth(*_bind(a, binding))
        if t != Truth.TRUE:
            res.evaluated.append(("setting", atom_str(a, binding), t))
    return res


def _evaluate_premise(prop: Proposition, facts: Facts, binding: dict) -> Result:
    """evaluate all premise parts under the binding and derive the verdict"""
    res = Result(prop, Verdict.UNDECIDED, binding)
    truths = []

    # plain premise atoms: direct lookup
    for a in prop.premise:
        t = facts.truth(*_bind(a, binding))
        truths.append(t)
        res.evaluated.append(("premise", atom_str(a, binding), t))

    # premise subscopes: a single-atom NOT is the negated lookup, everything else is unknown
    for kind, a in prop.premise_other:
        if kind == "NOT":
            t = negate(facts.truth(*_bind(a, binding)))
            res.evaluated.append(("premise", f"NOT {atom_str(a, binding)}", t))
        else:
            # here `kind` is the scope item itself
            t = Truth.UNKNOWN
            res.evaluated.append(("premise", f"{kind.R64__has_scope_type} scope (outside fragment)", t))
        truths.append(t)

    # verdict: the premise is a conjunction, so one false part suffices for a violation
    concl = " AND ".join(atom_str(a, binding) for a in prop.assertion)
    if Truth.FALSE in truths:
        res.verdict = Verdict.PREMISE_VIOLATED
        # a theorem says nothing if its premise fails; a definition is an equivalence: premise false => assertion false
        res.conclusion = f"NOT ({concl})" if prop.is_definition else "(no statement)"
        if prop.is_definition and len(prop.assertion) == 1 and not prop.assertion_other:
            # NOT (A AND B) cannot be split into single negated atoms, so only one-atom assertions are derived
            res.derived = [(_bind(prop.assertion[0], binding), False)]
    elif all(t == Truth.TRUE for t in truths):
        res.verdict = Verdict.APPLIES
        res.conclusion = concl
        res.derived = [(_bind(a, binding), True) for a in prop.assertion]
    # otherwise the verdict stays UNDECIDED and nothing is derived

    if prop.assertion_other and res.verdict != Verdict.UNDECIDED:
        # assertion parts outside the fragment are neither derived nor negated; at least say that they exist
        res.conclusion += f"  [+{len(prop.assertion_other)} assertion scope(s) outside fragment]"
    return res


# ----------------------------------------------------------------------------------------------------------------------
# evaluation against the reference answers and output
# ----------------------------------------------------------------------------------------------------------------------


def compare_with_claimed(example, results: list[Result]) -> list[tuple]:
    """compare the derived atoms with the 'claimed' scope (reference answers). Returns (claim_str, status, source)."""
    # claims: positive atoms of 'claimed' and single-atom NOT scopes as negative claims
    claimed = example.get_subscope("claimed")
    claims = [(a, True) for a in atoms_of_scope(claimed)]
    for sc in claimed.get_subscopes():
        atom = single_not_atom(sc)
        if atom is not None:
            claims.append((atom, False))

    # all derived atoms of all results, flattened: (key of the atom, positive?, result that derived it)
    derived = []
    for r in results:
        for atom, positive in r.derived:
            derived.append((_key(atom), positive, r))

    # one row per claim and deriving proposition; same atom with the same sign = confirmed, other sign = contradicted
    rows = []
    for atom, pos in claims:
        claim_str = ("" if pos else "NOT ") + atom_str(atom)
        hits = [(d_pos, r) for (k, d_pos, r) in derived if k == _key(atom)]
        if not hits:
            rows.append((claim_str, "not derived", ""))
        for d_pos, r in hits:
            status = "confirmed" if d_pos == pos else "CONTRADICTED"
            rows.append((claim_str, status, label(r.proposition.item)))
    return rows


def report(results: list[Result]) -> str:
    """readable report: verdict, binding, evaluated atoms and conclusion per result"""
    lines = []
    for r in results:
        lines.append(f"{label(r.proposition.item)}: {r.verdict.value}")
        if r.binding:
            lines.append("    binding: " + ", ".join(f"{label(k)}={label(v)}" for k, v in r.binding.items()))
        for part, a, t in r.evaluated:
            lines.append(f"    {part:8} {t.value:8} {a}")
        if r.conclusion:
            lines.append(f"    => {r.conclusion}")
    return "\n".join(lines)
