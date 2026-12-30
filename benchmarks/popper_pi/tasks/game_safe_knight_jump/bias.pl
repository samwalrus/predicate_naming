max_vars(3).
max_body(3).
max_clauses(3).
enable_pi.

head_pred(safe_jump,2).
body_pred(knight_jump,2).
body_pred(protected,1).
body_pred(fortified,1).
body_pred(exposed,1).

type(safe_jump,(square,square)).
type(knight_jump,(square,square)).
type(protected,(square,)).
type(fortified,(square,)).
type(exposed,(square,)).
