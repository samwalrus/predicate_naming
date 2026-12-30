% Coprime integers via Euclidean int_gcd(Num1, Num2, Gcd) helper.
% Target: coprime/2

int_gcd(Num, 0, Num) :- Num > 0.
int_gcd(Num1, Num2, Gcd) :- Num2 > 0, Rem is Num1 mod Num2, int_gcd(Num2, Rem, Gcd).
coprime(Num1, Num2) :- int_gcd(Num1, Num2, 1).
