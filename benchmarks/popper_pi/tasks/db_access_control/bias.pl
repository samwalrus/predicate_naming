max_vars(3).
max_body(2).
max_clauses(5).
enable_pi.

head_pred(can_access,2).
body_pred(direct_role,2).
body_pred(temp_role,2).
body_pred(read_perm,2).
body_pred(write_perm,2).

type(can_access,(user,resource)).
type(direct_role,(user,role)).
type(temp_role,(user,role)).
type(read_perm,(role,resource)).
type(write_perm,(role,resource)).
