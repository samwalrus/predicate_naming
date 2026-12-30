max_vars(3).
max_body(2).
max_clauses(5).
enable_pi.

head_pred(can_source,2).
body_pred(primary_vendor,2).
body_pred(backup_vendor,2).
body_pred(manufactures,2).
body_pred(distributes,2).

type(can_source,(client,item)).
type(primary_vendor,(client,vendor)).
type(backup_vendor,(client,vendor)).
type(manufactures,(vendor,item)).
type(distributes,(vendor,item)).
