max_vars(4).
max_body(4).
max_clauses(3).
enable_pi.

head_pred(valid_prefix,1).
body_pred(first_elem,2).
body_pred(second_elem,2).
body_pred(vowel,1).
body_pred(digit,1).
body_pred(consonant,1).

type(valid_prefix,(list,)).
type(first_elem,(list,element)).
type(second_elem,(list,element)).
type(vowel,(element,)).
type(digit,(element,)).
type(consonant,(element,)).
