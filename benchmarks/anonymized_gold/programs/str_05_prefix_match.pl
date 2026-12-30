% List starts with prefix via list_append(Prefix, Suffix, Full) helper.
% Target: has_prefix/2

list_append([], Suffix, Suffix).
list_append([Elem|Prefix], Suffix, [Elem|Combined]) :- list_append(Prefix, Suffix, Combined).
has_prefix(Prefix, FullList) :- list_append(Prefix, _, FullList).
