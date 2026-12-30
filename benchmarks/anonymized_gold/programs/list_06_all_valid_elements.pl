% Check all list elements are vowels or digits via alnum_special(Elem) helper.
% Target: all_special/1

alnum_special(Elem) :- vowel(Elem).
alnum_special(Elem) :- digit(Elem).
all_special([]).
all_special([Elem|Elems]) :- alnum_special(Elem), all_special(Elems).
