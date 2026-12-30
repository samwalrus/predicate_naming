% Paper reviewer conflict of interest via close_tie(Researcher, Researcher) helper.
% Target: has_conflict/2

close_tie(PersonA, PersonB) :- coauthor(PersonA, PersonB).
close_tie(PersonA, PersonB) :- coauthor(PersonB, PersonA).
close_tie(PersonA, PersonB) :- advisor(PersonA, PersonB).
close_tie(PersonA, PersonB) :- advisor(PersonB, PersonA).
has_conflict(Reviewer, Paper) :- authored(Author, Paper), close_tie(Reviewer, Author).
