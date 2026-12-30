% Two drugs target the same biological pathway via drug_pathway(Drug, Pathway) helper.
% Target: shared_pathway_drugs/2

drug_pathway(Drug, Pathway) :- binds_protein(Drug, Protein), in_pathway(Protein, Pathway).
shared_pathway_drugs(Drug1, Drug2) :- drug_pathway(Drug1, Pathway), drug_pathway(Drug2, Pathway), Drug1 \= Drug2.
