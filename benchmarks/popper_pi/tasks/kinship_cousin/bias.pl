max_vars(4).
max_body(3).
max_clauses(3).
enable_pi.

head_pred(cousin,2).
body_pred(mother,2).
body_pred(father,2).
body_pred(sibling,2).

type(cousin,(person,person)).
type(mother,(person,person)).
type(father,(person,person)).
type(sibling,(person,person)).
