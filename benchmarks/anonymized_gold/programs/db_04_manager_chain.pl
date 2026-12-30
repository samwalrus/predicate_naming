% Senior manager reporting chain via direct_manager(Employee, Manager) helper.
% Target: reports_to/2

direct_manager(Employee, Manager) :- team_lead(Manager, Employee).
direct_manager(Employee, Manager) :- dept_head(Manager, Employee).
reports_to(Employee, Boss) :- direct_manager(Employee, Boss).
reports_to(Employee, Boss) :- direct_manager(Employee, Lead), reports_to(Lead, Boss).
