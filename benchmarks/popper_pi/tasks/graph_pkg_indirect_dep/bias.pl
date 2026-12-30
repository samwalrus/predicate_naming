max_vars(4).
max_body(3).
max_clauses(3).
enable_pi.

head_pred(indirect_dep,2).
body_pred(depends,2).
body_pred(requires,2).

type(indirect_dep,(package,package)).
type(depends,(package,package)).
type(requires,(package,package)).
