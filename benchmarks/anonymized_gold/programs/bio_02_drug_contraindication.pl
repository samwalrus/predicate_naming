% Drug-patient contraindication via affects_organ(Drug, Organ) helper.
% Target: contraindicated/2

stresses_organ(Drug, Organ) :- metabolized_by(Drug, Organ), hepatotoxic(Drug).
stresses_organ(Drug, Organ) :- cleared_by(Drug, Organ), nephrotoxic(Drug).
contraindicated(Drug, Patient) :- stresses_organ(Drug, Organ), impaired_organ(Patient, Organ).
