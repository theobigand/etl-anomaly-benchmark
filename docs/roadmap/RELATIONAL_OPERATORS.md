# The two referential-integrity operators and T425 (#138, #131)

T425 of #131 delivered the declared-key operator `relational_faults.inject_orphans` (composite and polymorphic keys, natural
orphans measured and never labelled, a severity share) and the key declarations of 32 relational views. The synthetic unit
runner of #138 (`unit_runner`, P-REL) and the PostgreSQL experiment (#145) use the simpler `fault_protocols.break_foreign_key`
(a count of faults on one numeric key). They are two layers, not a duplicate, and they must agree on what a referential
fault is:

| Invariant | `fault_protocols` | `relational_faults` |
|---|---|---|
| only a row whose reference resolves is broken | yes | yes |
| the broken reference matches no parent row | yes | yes |
| natural orphans are never chosen and never labelled | yes (returned as the baseline) | yes (measured by `natural_orphans`) |
| the labelled rows are exactly the rows that changed, and only the reference column changes | yes | yes |
| the input is not modified, a seed gives the same fault | yes | yes |

`research/tests/test_relational_operators_agree.py` runs the same fixture through both and checks each line. They differ in
what they select (a count against a share of the delivered rows) and in what they support (one numeric key against composite
and polymorphic keys).

**Which one is used where.** The synthetic runner, the unit scoring tests and the PostgreSQL experiment use
`break_foreign_key`: their fixtures have one numeric key. Any scientific use of the relational unit on a registry view,
which declares composite or polymorphic keys, must use `inject_orphans` through the declared keys, and only after the unit is
approved (S03, D-13). The relational load rule of `relational_units.py` stays provisional.
