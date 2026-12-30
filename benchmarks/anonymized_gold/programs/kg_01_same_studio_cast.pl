% Two actors worked for the same director via worked_with_director(Actor, Director) helper.
% Target: shared_director/2

actor_director(Actor, Director) :- acted_in(Actor, Movie), directed(Director, Movie).
shared_director(Actor1, Actor2) :- actor_director(Actor1, Director), actor_director(Actor2, Director), Actor1 \= Actor2.
