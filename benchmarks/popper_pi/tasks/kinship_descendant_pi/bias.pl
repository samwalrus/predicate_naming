max_vars(4).
max_body(2).
max_clauses(4).
enable_pi.
enable_recursion.

head_pred(descendant,2).
body_pred(mother,2).
body_pred(father,2).

type(descendant,(person,person)).
type(mother,(person,person)).
type(father,(person,person)).
