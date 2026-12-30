% Two-hop cheap flight route via cheap_flight(Origin, Dest) threshold helper.
% Target: cheap_connection/2

cheap_flight(Origin, Dest) :- flight_cost(Origin, Dest, Cost), Cost =< 200.
cheap_connection(Origin, FinalDest) :- cheap_flight(Origin, Layover), cheap_flight(Layover, FinalDest).
