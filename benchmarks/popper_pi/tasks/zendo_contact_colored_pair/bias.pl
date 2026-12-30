max_vars(4).
max_body(4).
max_clauses(3).
enable_pi.

head_pred(zendo,1).
body_pred(piece,2).
body_pred(contact,2).
body_pred(red,1).
body_pred(yellow,1).
body_pred(blue,1).
body_pred(green,1).

type(zendo,(state,)).
type(piece,(state,piece)).
type(contact,(piece,piece)).
type(red,(piece,)).
type(yellow,(piece,)).
type(blue,(piece,)).
type(green,(piece,)).
