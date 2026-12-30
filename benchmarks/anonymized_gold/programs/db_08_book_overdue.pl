% Library member with overdue item via overdue_loan(Member, Book) helper.
% Target: blocked_member/1

overdue_loan(Member, Book) :- borrowed(Member, Book, Days), Days > 14, \+ returned(Member, Book).
blocked_member(Member) :- overdue_loan(Member, _).
