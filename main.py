"""toy applicability check: run the target propositions against the toy example and compare with 'claimed'"""

import pyirk as p

import checker
import core

# build (if outdated) and load the FNL graph and the toy module
fnl_mod, toy_mod = core.load_graph()

# the facts the checker may use: the 'given' scope of the example
example = p.ds.get_item_by_label("toy cube function")
facts = checker.Facts(example)

# target propositions, selected by label (S1: both definitions of 'bijective', S2: 'diffeomorphism')
targets = ["definition of bijective", "definition of diffeomorphism"]
props = [
    checker.Proposition.read(it)
    for it in p.ds.items.values()
    if any(it.R1.value.startswith(t) for t in targets) and it.base_uri == fnl_mod.__URI__
]

# check each proposition and print the report
results = []
for prop in props:
    res = checker.check(prop, facts)
    results.extend(res)
    print(checker.report(res))
    print()

# compare the derived atoms with the reference answers ('claimed' is not an input of the checker)
print("comparison with 'claimed':")
for claim, status, source in checker.compare_with_claimed(example, results):
    print(f"    {status:12} {claim}   {source}")
