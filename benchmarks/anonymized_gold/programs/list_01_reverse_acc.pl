% Classic tail-recursive list reversal via reverse_acc(List, Acc, Reversed) helper.
% Target: list_reversed/2

reverse_acc([], Acc, Acc).
reverse_acc([Elem|Elems], Acc, Reversed) :- reverse_acc(Elems, [Elem|Acc], Reversed).
list_reversed(List, Reversed) :- reverse_acc(List, [], Reversed).
