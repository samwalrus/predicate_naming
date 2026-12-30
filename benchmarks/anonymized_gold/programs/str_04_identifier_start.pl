% Valid identifier token using ident_char(Char) helper.
% Target: valid_ident/1

ident_char(Char) :- letter(Char).
ident_char(Char) :- digit(Char).
ident_char(Char) :- underscore(Char).
valid_ident([First|Rest]) :- letter(First), all_ident_chars(Rest).
all_ident_chars([]).
all_ident_chars([Char|Chars]) :- ident_char(Char), all_ident_chars(Chars).
