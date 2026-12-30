% Word contains two adjacent vowels via is_vowel(Letter) helper.
% Target: has_vowel_pair/1

is_vowel(Char) :- front_vowel(Char).
is_vowel(Char) :- back_vowel(Char).
has_vowel_pair([Char1, Char2|_]) :- is_vowel(Char1), is_vowel(Char2).
has_vowel_pair([_|Rest]) :- has_vowel_pair(Rest).
