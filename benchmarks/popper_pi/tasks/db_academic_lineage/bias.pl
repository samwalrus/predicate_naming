max_vars(4).
max_body(2).
max_clauses(3).
enable_pi.

head_pred(academic_grandparent,2).
body_pred(phd_advisor,2).
body_pred(postdoc_mentor,2).

type(academic_grandparent,(scholar,scholar)).
type(phd_advisor,(scholar,scholar)).
type(postdoc_mentor,(scholar,scholar)).
