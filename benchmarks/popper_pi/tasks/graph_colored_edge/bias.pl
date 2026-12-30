max_vars(3).
max_body(3).
max_clauses(3).
enable_pi.

head_pred(valid_link,2).
body_pred(edge,2).
body_pred(red,1).
body_pred(blue,1).
body_pred(green,1).
body_pred(yellow,1).

type(valid_link,(node,node)).
type(edge,(node,node)).
type(red,(node,)).
type(blue,(node,)).
type(green,(node,)).
type(yellow,(node,)).
