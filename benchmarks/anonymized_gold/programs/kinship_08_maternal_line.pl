% Grandmother via female_parent helper filtering parent by female/1.
% Target: grandmother/2

female_parent(Mother, Child) :- parent(Mother, Child), female(Mother).
grandmother(Grandmother, Grandchild) :- female_parent(Grandmother, Parent), parent(Parent, Grandchild).
