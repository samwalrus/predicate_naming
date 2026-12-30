% Tail-recursive list length via length_acc(List, Acc, Length) with singleton head.
% Target: list_length/2

length_acc([], Length, Length).
length_acc([_|Tail], Acc, Length) :- NextAcc is Acc + 1, length_acc(Tail, NextAcc, Length).
list_length(List, Length) :- length_acc(List, 0, Length).
