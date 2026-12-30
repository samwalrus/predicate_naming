max_vars(4).
max_body(2).
max_clauses(5).
enable_pi.

head_pred(aunt_or_uncle,2).
body_pred(mother,2).
body_pred(father,2).
body_pred(brother,2).
body_pred(sister,2).

type(aunt_or_uncle,(person,person)).
type(mother,(person,person)).
type(father,(person,person)).
type(brother,(person,person)).
type(sister,(person,person)).
