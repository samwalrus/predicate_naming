max_vars(4).
max_body(2).
max_clauses(2).
enable_pi.

head_pred(valid_three_hop,2).
body_pred(edge,2).
body_pred(start_node,1).
body_pred(end_node,1).

type(valid_three_hop,(node,node)).
type(edge,(node,node)).
type(start_node,(node,)).
type(end_node,(node,)).
