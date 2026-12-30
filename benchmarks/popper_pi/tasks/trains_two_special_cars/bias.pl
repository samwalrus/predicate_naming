max_vars(4).
max_body(4).
max_clauses(3).
enable_pi.

head_pred(eastbound,1).
body_pred(has_car,2).
body_pred(coupled,2).
body_pred(short,1).
body_pred(long,1).
body_pred(roof_closed,1).
body_pred(roof_open,1).

type(eastbound,(train,)).
type(has_car,(train,car)).
type(coupled,(car,car)).
type(short,(car,)).
type(long,(car,)).
type(roof_closed,(car,)).
type(roof_open,(car,)).
