% Code token where first two chars are alphanumeric_upper (upper or digit).
% Target: valid_code/1

upper_or_digit(Char) :- upper(Char).
upper_or_digit(Char) :- digit(Char).
valid_code(Token) :- first_char(Token, First), second_char(Token, Second), upper_or_digit(First), upper_or_digit(Second).
