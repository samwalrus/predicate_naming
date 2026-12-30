max_vars(4).
max_body(3).
max_clauses(3).
enable_pi.

head_pred(great_grandparent,2).
body_pred(mother,2).
body_pred(father,2).

type(great_grandparent,(person,person)).
type(mother,(person,person)).
type(father,(person,person)).
