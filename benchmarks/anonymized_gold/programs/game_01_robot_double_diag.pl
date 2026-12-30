% Robot two diagonal steps via step_diagonal(Start, Next) macro helper.
% Target: two_diagonals/2

step_diagonal(Start, End) :- move_right(Start, Mid), move_up(Mid, End).
two_diagonals(Origin, Dest) :- step_diagonal(Origin, Midpoint), step_diagonal(Midpoint, Dest).
