% Passable maze corridor using passable_cell(Cell) helper avoiding traps/walls.
% Target: safe_two_step_maze/2

passable_step(FromCell, ToCell) :- adj(FromCell, ToCell), \+ wall(ToCell), \+ trap(ToCell).
safe_two_step_maze(StartCell, EndCell) :- passable_step(StartCell, MidCell), passable_step(MidCell, EndCell).
