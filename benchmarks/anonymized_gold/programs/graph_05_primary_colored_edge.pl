% Edge connecting two primary-colored nodes via unary primary_color/1 helper.
% Target: primary_edge/2

primary_colored(Node) :- red(Node).
primary_colored(Node) :- blue(Node).
primary_colored(Node) :- yellow(Node).
primary_edge(Source, Target) :- edge(Source, Target), primary_colored(Source), primary_colored(Target).
