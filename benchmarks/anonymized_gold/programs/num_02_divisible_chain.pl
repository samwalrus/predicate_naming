% Three-number divisibility chain via divides(Divisor, Dividend) helper.
% Target: divisible_chain/3

divides(Divisor, Dividend) :- Divisor > 0, Rem is Dividend mod Divisor, Rem =:= 0.
divisible_chain(Small, Mid, Large) :- divides(Small, Mid), divides(Mid, Large).
