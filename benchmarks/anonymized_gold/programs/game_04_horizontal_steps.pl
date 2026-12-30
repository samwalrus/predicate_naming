% Two horizontal steps via horizontal_step(State, NextState) helper.
% Target: two_horizontal/2

horizontal_step(State, NextState) :- move_left(State, NextState).
horizontal_step(State, NextState) :- move_right(State, NextState).
two_horizontal(Start, End) :- horizontal_step(Start, Mid), horizontal_step(Mid, End).
