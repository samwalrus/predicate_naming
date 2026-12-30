max_vars(4).
max_body(2).
max_clauses(3).
enable_pi.

head_pred(transferred_twice,3).
body_pred(sold,3).
body_pred(gifted,3).

type(transferred_twice,(person,person,item)).
type(sold,(person,person,item)).
type(gifted,(person,person,item)).
