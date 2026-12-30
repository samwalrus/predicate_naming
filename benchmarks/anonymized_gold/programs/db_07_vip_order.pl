% VIP customer detection via luxury_item_order(Customer, Order) conjunctive helper.
% Target: vip_customer/1

high_value_order(Customer, Order) :- placed_order(Customer, Order), order_item(Order, Item), expensive(Item).
vip_customer(Customer) :- verified(Customer), high_value_order(Customer, Order1), high_value_order(Customer, Order2), Order1 \= Order2.
