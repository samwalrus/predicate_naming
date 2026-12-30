% Adjacent matching bracket pair via matching_brackets(Open, Close) helper.
% Target: has_empty_pair/1

matching_brackets(Open, Close) :- paren_pair(Open, Close).
matching_brackets(Open, Close) :- brace_pair(Open, Close).
has_empty_pair([Open, Close|_]) :- matching_brackets(Open, Close).
has_empty_pair([_|Rest]) :- has_empty_pair(Rest).
