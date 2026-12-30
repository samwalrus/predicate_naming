% Factorial check via fact_acc(N, Acc, Result) tail-recursive helper.
% Target: factorial/2

fact_acc(0, Result, Result).
fact_acc(Num, Acc, Result) :- Num > 0, NextAcc is Acc * Num, PrevNum is Num - 1, fact_acc(PrevNum, NextAcc, Result).
factorial(Num, Result) :- fact_acc(Num, 1, Result).
