max_vars(4).
max_body(2).
max_clauses(4).
enable_pi.
enable_recursion.

head_pred(ancestor,2).
body_pred(father,2).
body_pred(mother,2).

type(ancestor,(person,person)).
type(father,(person,person)).
type(mother,(person,person)).
