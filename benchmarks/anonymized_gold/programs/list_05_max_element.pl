% Maximum element in non-empty list via max_acc(Nums, CurrentMax, Max) helper.
% Target: list_max/2

max_acc([], Max, Max).
max_acc([Num|Nums], CurrentMax, Max) :- Num >= CurrentMax, max_acc(Nums, Num, Max).
max_acc([Num|Nums], CurrentMax, Max) :- Num < CurrentMax, max_acc(Nums, CurrentMax, Max).
list_max([First|Rest], Max) :- max_acc(Rest, First, Max).
