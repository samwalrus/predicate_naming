% Hand contains two distinct royal cards via royal_card(Card) helper.
% Target: has_royal_pair/1

royal_card(Card) :- king(Card).
royal_card(Card) :- queen(Card).
royal_card(Card) :- jack(Card).
has_royal_pair(Hand) :- in_hand(Hand, Card1), in_hand(Hand, Card2), Card1 \= Card2, royal_card(Card1), royal_card(Card2).
