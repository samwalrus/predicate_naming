% Undirected two-hop walk using symmetric adjacent helper over directed edges.
% Target: two_hop_neighbors/2

adjacent(Node1, Node2) :- edge(Node1, Node2).
adjacent(Node1, Node2) :- edge(Node2, Node1).
two_hop_neighbors(Start, Target) :- adjacent(Start, Bridge), adjacent(Bridge, Target), Start \= Target.
