% Two-step item transfer via ternary transfer(FromPerson, ToPerson, Item) helper.
% Target: transferred_twice/3

transferred_item(Sender, Receiver, Item) :- sold(Sender, Receiver, Item).
transferred_item(Sender, Receiver, Item) :- gifted(Sender, Receiver, Item).
transferred_twice(OriginalOwner, FinalOwner, Item) :- transferred_item(OriginalOwner, MiddleOwner, Item), transferred_item(MiddleOwner, FinalOwner, Item).
