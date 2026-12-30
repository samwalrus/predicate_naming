% DNA reverse-complement check via base_complement(Base1, Base2) helper.
% Target: complementary_strands/2

base_complement(Base1, Base2) :- watson_crick(Base1, Base2).
base_complement(Base1, Base2) :- watson_crick(Base2, Base1).
complementary_strands([], []).
complementary_strands([Base1|Rest1], [Base2|Rest2]) :- base_complement(Base1, Base2), complementary_strands(Rest1, Rest2).
