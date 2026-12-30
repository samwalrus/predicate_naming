max_vars(4).
max_body(3).
max_clauses(3).
enable_pi.

head_pred(two_hop_route,2).
body_pred(road,2).
body_pred(rail,2).

type(two_hop_route,(city,city)).
type(road,(city,city)).
type(rail,(city,city)).
