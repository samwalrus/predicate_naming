% Detect duplicate element in list via list_member(Elem, List) helper.
% Target: has_duplicate/1

list_member(Elem, [Elem|_]).
list_member(Elem, [_|Tail]) :- list_member(Elem, Tail).
has_duplicate([Elem|Elems]) :- list_member(Elem, Elems).
has_duplicate([_|Elems]) :- has_duplicate(Elems).
