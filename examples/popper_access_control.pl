inv1(A, B) :- direct_role(B, A).
inv1(A, B) :- temp_role(B, A).
can_access(A, B) :- inv1(C, A), write_perm(C, B).
can_access(A, B) :- inv1(C, A), read_perm(C, B).
