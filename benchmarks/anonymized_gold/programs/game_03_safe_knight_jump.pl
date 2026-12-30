% Safe knight jump between squares satisfying safe_square(Square) helper.
% Target: safe_jump/2

safe_square(Square) :- protected(Square).
safe_square(Square) :- fortified(Square).
safe_jump(FromSq, ToSq) :- knight_jump(FromSq, ToSq), safe_square(FromSq), safe_square(ToSq).
