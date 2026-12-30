% Aunt or uncle via sibling and parent helpers.
% Target: aunt_or_uncle/2

sibling(Person1, Person2) :- brother(Person1, Person2).
sibling(Person1, Person2) :- sister(Person1, Person2).
parent(Parent, Child) :- mother(Parent, Child).
parent(Parent, Child) :- father(Parent, Child).
aunt_or_uncle(AuntUncle, Nibling) :- sibling(AuntUncle, Parent), parent(Parent, Nibling).
