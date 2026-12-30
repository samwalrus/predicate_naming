% Two integers share parity via is_even(Num) helper.
% Target: same_parity/2

is_even(Num) :- Rem is Num mod 2, Rem =:= 0.
same_parity(Num1, Num2) :- is_even(Num1), is_even(Num2).
same_parity(Num1, Num2) :- \+ is_even(Num1), \+ is_even(Num2).
