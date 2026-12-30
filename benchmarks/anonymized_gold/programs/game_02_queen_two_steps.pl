% Chess queen two-step reach via queen_step(FromSquare, ToSquare) helper.
% Target: two_queen_steps/2

queen_step(FromSq, ToSq) :- rook_step(FromSq, ToSq).
queen_step(FromSq, ToSq) :- bishop_step(FromSq, ToSq).
two_queen_steps(StartSq, EndSq) :- queen_step(StartSq, MidSq), queen_step(MidSq, EndSq).
