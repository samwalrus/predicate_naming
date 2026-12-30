% Parent-in-law via symmetric spouse helper and parent helper.
% Target: parent_in_law/2

spouse(Person1, Person2) :- married(Person1, Person2).
spouse(Person1, Person2) :- married(Person2, Person1).
parent_in_law(ParentInLaw, ChildInLaw) :- parent(ParentInLaw, Partner), spouse(Partner, ChildInLaw).
