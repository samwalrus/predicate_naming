% City reachability over direct road or rail link helper.
% Target: reachable/2

direct_link(Origin, Destination) :- road(Origin, Destination).
direct_link(Origin, Destination) :- rail(Origin, Destination).
reachable(Start, End) :- direct_link(Start, End).
reachable(Start, End) :- direct_link(Start, Mid), reachable(Mid, End).
