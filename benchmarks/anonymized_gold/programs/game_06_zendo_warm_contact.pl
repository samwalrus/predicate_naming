% Zendo structure with touching warm-colored pieces via warm_color(Piece) helper.
% Target: zendo_warm_pair/1

warm_piece(Piece) :- red(Piece).
warm_piece(Piece) :- yellow(Piece).
zendo_warm_pair(State) :- piece(State, Piece1), piece(State, Piece2), contact(Piece1, Piece2), warm_piece(Piece1), warm_piece(Piece2).
