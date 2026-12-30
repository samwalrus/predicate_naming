% Pythagorean triple check via int_square(Num, Square) helper.
% Target: pythagorean_triple/3

int_square(Num, Square) :- Square is Num * Num.
pythagorean_triple(SideA, SideB, Hypotenuse) :- SideA > 0, SideB > 0, Hypotenuse > 0, int_square(SideA, SqA), int_square(SideB, SqB), int_square(Hypotenuse, SqC), SqC =:= SqA + SqB.
