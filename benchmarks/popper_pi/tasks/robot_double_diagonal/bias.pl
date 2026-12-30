max_vars(3).
max_body(2).
max_clauses(2).
enable_pi.

head_pred(two_diagonals,2).
body_pred(move_right,2).
body_pred(move_up,2).

type(two_diagonals,(state,state)).
type(move_right,(state,state)).
type(move_up,(state,state)).
