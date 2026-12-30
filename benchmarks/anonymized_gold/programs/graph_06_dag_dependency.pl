% Transitive software dependency over direct runtime/build dependency helper.
% Target: transitive_dep/2

direct_dep(Package, Dep) :- runtime_dep(Package, Dep).
direct_dep(Package, Dep) :- build_dep(Package, Dep).
transitive_dep(Package, Dep) :- direct_dep(Package, Dep).
transitive_dep(Package, Dep) :- direct_dep(Package, MidPkg), transitive_dep(MidPkg, Dep).
