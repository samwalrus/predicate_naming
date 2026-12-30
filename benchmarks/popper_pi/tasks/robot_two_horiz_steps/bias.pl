max_vars(3).
max_body(2).
max_clauses(3).
enable_pi.

head_pred(two_horiz,2).
body_pred(move_left,2).
body_pred(move_right,2).
body_pred(move_up,2).
body_pred(move_down,2).

type(two_horiz,(state,state)).
type(move_left,(state,state)).
type(move_right,(state,state)).
type(move_up,(state,state)).
type(move_down,(state,state)).
