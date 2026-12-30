% Interval overlap check via point_in_interval(Point, Low, High) helper.
% Target: intervals_overlap/4

in_interval(Point, Low, High) :- Point >= Low, Point =< High.
intervals_overlap(Low1, High1, Low2, High2) :- in_interval(Low1, Low2, High2).
intervals_overlap(Low1, High1, Low2, High2) :- in_interval(Low2, Low1, High1).
