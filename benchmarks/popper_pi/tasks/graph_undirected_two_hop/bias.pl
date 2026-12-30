max_vars(4).
max_body(2).
max_clauses(3).
enable_pi.

head_pred(undirected_two_hop,2).
body_pred(edge,2).

type(undirected_two_hop,(node,node)).
type(edge,(node,node)).
