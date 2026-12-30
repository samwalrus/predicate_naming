max_vars(4).
max_body(4).
max_clauses(3).
enable_pi.

head_pred(valid_code,1).
body_pred(first_char,2).
body_pred(second_char,2).
body_pred(upper,1).
body_pred(digit,1).
body_pred(lower,1).

type(valid_code,(token,)).
type(first_char,(token,char)).
type(second_char,(token,char)).
type(upper,(char,)).
type(digit,(char,)).
type(lower,(char,)).
