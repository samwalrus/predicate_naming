% Service exposed to critical CVE via service_uses_lib(Service, Library) helper.
% Target: vulnerable_service/1

uses_library(Service, Library) :- direct_import(Service, Library).
uses_library(Service, Library) :- direct_import(Service, MidLib), lib_depends(MidLib, Library).
vulnerable_service(Service) :- uses_library(Service, Library), has_cve(Library, Cve), critical(Cve).
