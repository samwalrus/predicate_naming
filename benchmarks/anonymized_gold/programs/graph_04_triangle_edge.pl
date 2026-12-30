% Nodes sharing a directed common neighbor via out_neighbor / two_step check.
% Target: in_triangle/3

connected_pair(NodeA, NodeB) :- edge(NodeA, NodeB).
connected_pair(NodeA, NodeB) :- edge(NodeB, NodeA).
in_triangle(First, Second, Third) :- connected_pair(First, Second), connected_pair(Second, Third), connected_pair(Third, First), First \= Second, Second \= Third, First \= Third.
