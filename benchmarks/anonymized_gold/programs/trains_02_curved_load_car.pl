% Train carrying curved load via car_with_round_load(Car) helper.
% Target: has_two_round_cars/1

car_with_round_load(Car) :- has_load(Car, Load), circle(Load).
car_with_round_load(Car) :- has_load(Car, Load), oval(Load).
has_two_round_cars(Train) :- has_car(Train, Car1), has_car(Train, Car2), Car1 \= Car2, car_with_round_load(Car1), car_with_round_load(Car2).
