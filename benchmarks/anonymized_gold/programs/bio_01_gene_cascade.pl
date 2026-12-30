% Two-step gene regulatory cascade via regulates(Regulator, Target) helper.
% Target: indirectly_regulates/2

regulates(Regulator, Target) :- activates(Regulator, Target).
regulates(Regulator, Target) :- inhibits(Regulator, Target).
indirectly_regulates(Upstream, Downstream) :- regulates(Upstream, Mediator), regulates(Mediator, Downstream).
