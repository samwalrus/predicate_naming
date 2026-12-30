% RBAC user access via effective_role and role_permission helpers.
% Target: can_access/2

user_role(User, Role) :- direct_role(User, Role).
user_role(User, Role) :- delegated_role(User, Role).
role_permits(Role, Resource) :- read_perm(Role, Resource).
role_permits(Role, Resource) :- write_perm(Role, Resource).
can_access(User, Resource) :- user_role(User, Role), role_permits(Role, Resource).
