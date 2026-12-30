max_vars(4).
max_body(2).
max_clauses(4).
enable_pi.
enable_recursion.

head_pred(any_prereq,2).
body_pred(mandatory_prereq,2).
body_pred(recommended_prereq,2).

type(any_prereq,(course,course)).
type(mandatory_prereq,(course,course)).
type(recommended_prereq,(course,course)).
