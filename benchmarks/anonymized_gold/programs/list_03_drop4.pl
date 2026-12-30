% Drop 4 elements from a list via drop_two(List, Rest) helper.
% Target: drop_four/2

drop_two([_, _|Tail], Tail).
drop_four(List, Rest) :- drop_two(List, MidList), drop_two(MidList, Rest).
