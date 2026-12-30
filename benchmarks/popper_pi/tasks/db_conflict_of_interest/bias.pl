max_vars(4).
max_body(2).
max_clauses(3).
enable_pi.

head_pred(indirect_conflict,2).
body_pred(coauthor,2).
body_pred(advisor,2).

type(indirect_conflict,(researcher,researcher)).
type(coauthor,(researcher,researcher)).
type(advisor,(researcher,researcher)).
