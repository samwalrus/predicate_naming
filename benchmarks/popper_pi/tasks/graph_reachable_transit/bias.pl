max_vars(4).
max_body(2).
max_clauses(4).
enable_pi.
enable_recursion.

head_pred(reachable,2).
body_pred(road,2).
body_pred(rail,2).

type(reachable,(city,city)).
type(road,(city,city)).
type(rail,(city,city)).
