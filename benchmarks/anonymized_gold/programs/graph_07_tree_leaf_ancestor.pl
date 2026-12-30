% Node above a leaf in a tree using leaf_node/1 (negation + singleton) helper.
% Target: has_leaf_child/1

leaf_node(Node) :- tree_node(Node), \+ tree_child(Node, _).
has_leaf_child(Parent) :- tree_child(Parent, Child), leaf_node(Child).
