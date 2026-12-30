% Filter list keeping positive even numbers via pos_even(Num) helper.
% Target: filter_pos_even/2

pos_even(Num) :- Num > 0, Rem is Num mod 2, Rem =:= 0.
filter_pos_even([], []).
filter_pos_even([Num|Nums], [Num|Filtered]) :- pos_even(Num), filter_pos_even(Nums, Filtered).
filter_pos_even([Num|Nums], Filtered) :- \+ pos_even(Num), filter_pos_even(Nums, Filtered).
