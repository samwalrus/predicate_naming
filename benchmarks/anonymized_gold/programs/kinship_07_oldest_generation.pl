% Root ancestor (person with children but no recorded parents) using singleton has_parent/1.
% Target: founder/1

has_parent(Child) :- parent(_, Child).
founder(Person) :- parent(Person, _), \+ has_parent(Person).
