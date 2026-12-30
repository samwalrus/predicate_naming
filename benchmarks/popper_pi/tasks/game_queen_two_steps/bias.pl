max_vars(4).
max_body(2).
max_clauses(3).
enable_pi.

head_pred(two_queen_steps,2).
body_pred(rook_step,2).
body_pred(bishop_step,2).

type(two_queen_steps,(square,square)).
type(rook_step,(square,square)).
type(bishop_step,(square,square)).
