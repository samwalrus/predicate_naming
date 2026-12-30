% Sum of list elements via tail-recursive sum_acc(Nums, Acc, Total) helper.
% Target: list_sum/2

sum_acc([], Total, Total).
sum_acc([Num|Nums], Acc, Total) :- NextAcc is Acc + Num, sum_acc(Nums, NextAcc, Total).
list_sum(Nums, Total) :- sum_acc(Nums, 0, Total).
