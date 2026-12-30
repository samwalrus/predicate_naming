% Eastbound train with two coupled short closed cars via compact_closed_car(Car) helper.
% Target: eastbound/1

short_closed_car(Car) :- short(Car), roof_closed(Car).
eastbound(Train) :- has_car(Train, Car1), has_car(Train, Car2), coupled(Car1, Car2), short_closed_car(Car1), short_closed_car(Car2).
