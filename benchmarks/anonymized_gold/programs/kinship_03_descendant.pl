% Descendant via reversed child_parent(Child, Parent) helper.
% Target: descendant/2

child_parent(Child, Parent) :- mother(Parent, Child).
child_parent(Child, Parent) :- father(Parent, Child).
descendant(Descendant, Ancestor) :- child_parent(Descendant, Ancestor).
descendant(Descendant, Ancestor) :- child_parent(Descendant, Parent), descendant(Parent, Ancestor).
