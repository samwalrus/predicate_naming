% Four-hop path via conjunctive two_hop_path macro helper.
% Target: four_hop_path/2

two_hop_path(Source, Target) :- edge(Source, Middle), edge(Middle, Target).
four_hop_path(Start, End) :- two_hop_path(Start, Midpoint), two_hop_path(Midpoint, End).
