% Recursive ancestor via parent_child(Parent, Child) helper.
% Target: ancestor/2

parent_child(Parent, Child) :- mother(Parent, Child).
parent_child(Parent, Child) :- father(Parent, Child).
ancestor(Ancestor, Descendant) :- parent_child(Ancestor, Descendant).
ancestor(Ancestor, Descendant) :- parent_child(Ancestor, Intermediate), ancestor(Intermediate, Descendant).
