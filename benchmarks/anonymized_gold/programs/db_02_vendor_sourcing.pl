% Client sourcing item via approved_vendor and supplies helpers (2 multi-type helpers).
% Target: can_source/2

approved_vendor(Client, Vendor) :- primary_vendor(Client, Vendor).
approved_vendor(Client, Vendor) :- backup_vendor(Client, Vendor).
supplies_item(Vendor, Item) :- manufactures(Vendor, Item).
supplies_item(Vendor, Item) :- distributes(Vendor, Item).
can_source(Client, Item) :- approved_vendor(Client, Vendor), supplies_item(Vendor, Item).
