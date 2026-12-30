% Palindrome list check via list_reverse helper.
% Target: palindrome/1

rev_acc([], Reversed, Reversed).
rev_acc([Head|Tail], Acc, Reversed) :- rev_acc(Tail, [Head|Acc], Reversed).
palindrome(List) :- rev_acc(List, [], List).
