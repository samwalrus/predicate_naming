% Insertion sort via insert_ordered(Elem, Sorted, Result) helper.
% Target: insertion_sort/2

insert_ordered(Elem, [], [Elem]).
insert_ordered(Elem, [Head|Tail], [Elem, Head|Tail]) :- Elem =< Head.
insert_ordered(Elem, [Head|Tail], [Head|Inserted]) :- Elem > Head, insert_ordered(Elem, Tail, Inserted).
insertion_sort([], []).
insertion_sort([Elem|Elems], Sorted) :- insertion_sort(Elems, SortedTail), insert_ordered(Elem, SortedTail, Sorted).
