% First cousin via shared-parent sibling helper and parent helper (2 helpers).
% Target: cousin/2

parent(Parent, Child) :- mother(Parent, Child).
parent(Parent, Child) :- father(Parent, Child).
sibling(Person1, Person2) :- parent(Parent, Person1), parent(Parent, Person2), Person1 \= Person2.
cousin(Person1, Person2) :- parent(Parent1, Person1), parent(Parent2, Person2), sibling(Parent1, Parent2).
