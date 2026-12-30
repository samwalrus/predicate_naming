max_vars(4).
max_body(2).
max_clauses(3).
enable_pi.

head_pred(priority_customer,1).
body_pred(ordered,2).
body_pred(item_in,2).
body_pred(high_value,1).
body_pred(low_value,1).
body_pred(verified,1).
body_pred(unverified,1).

type(priority_customer,(customer,)).
type(ordered,(customer,order)).
type(item_in,(order,item)).
type(high_value,(item,)).
type(low_value,(item,)).
type(verified,(customer,)).
type(unverified,(customer,)).
