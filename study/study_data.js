window.STUDY_DATA = {
  "version": "1.0.0",
  "title": "Prolog Predicate & Variable Naming Comprehension Study",
  "estimated_minutes": "8-10",
  "conditions": [
    "raw_ilp",
    "predicate_only",
    "neuro_symbolic",
    "neuro_symbolic_le"
  ],
  "latin_square": [
    [
      "raw_ilp",
      "predicate_only",
      "neuro_symbolic",
      "neuro_symbolic_le"
    ],
    [
      "predicate_only",
      "neuro_symbolic",
      "neuro_symbolic_le",
      "raw_ilp"
    ],
    [
      "neuro_symbolic",
      "neuro_symbolic_le",
      "raw_ilp",
      "predicate_only"
    ],
    [
      "neuro_symbolic_le",
      "raw_ilp",
      "predicate_only",
      "neuro_symbolic"
    ]
  ],
  "query_prediction": [
    {
      "id": "qp_access",
      "source_id": "popper_pi/db_access_control",
      "title": "Access Control Permissions",
      "domain": "Access Control (RBAC)",
      "facts": "direct_role(alice, admin).\ntemp_role(bob, reviewer).\nwrite_perm(admin, prod_db).\nread_perm(reviewer, staging_log).\nread_perm(ops, prod_db).",
      "fact_glossary": "`direct_role(User, Role)` / `temp_role(User, Role)`: User holds Role. `read_perm(Role, Resource)` / `write_perm(Role, Resource)`: Role grants permission on Resource.",
      "options": [
        {
          "query": "can_access(bob, staging_log)",
          "is_correct": true
        },
        {
          "query": "can_access(staging_log, bob)",
          "is_correct": false
        },
        {
          "query": "can_access(bob, prod_db)",
          "is_correct": false
        },
        {
          "query": "can_access(admin, prod_db)",
          "is_correct": false
        }
      ],
      "explanation": "Popper invented the helper in reversed order (`Role, User`). Since `temp_role(bob, reviewer)` and `read_perm(reviewer, staging_log)` hold, `can_access(bob, staging_log)` succeeds.",
      "variants": {
        "raw_ilp": {
          "program": "inv1(A, B) :- direct_role(B, A).\ninv1(A, B) :- temp_role(B, A).\ncan_access(A, B) :- inv1(C, A), write_perm(C, B).\ncan_access(A, B) :- inv1(C, A), read_perm(C, B).",
          "clauses": [
            "inv1(A, B) :- direct_role(B, A).",
            "inv1(A, B) :- temp_role(B, A).",
            "can_access(A, B) :- inv1(C, A), write_perm(C, B).",
            "can_access(A, B) :- inv1(C, A), read_perm(C, B)."
          ],
          "pred_map": {
            "inv1": "inv1"
          },
          "clause_var_maps": [
            {
              "A": "A",
              "B": "B"
            },
            {
              "A": "A",
              "B": "B"
            },
            {
              "A": "A",
              "B": "B",
              "C": "C"
            },
            {
              "A": "A",
              "B": "B",
              "C": "C"
            }
          ],
          "glosses": [
            {
              "key": "inv1",
              "signature": "inv1(A, B)",
              "owl_correspondence": "owl:inverseOf + rdfs:subPropertyOf union",
              "nameability_verdict": "coherent",
              "logical_english": "The relation `inv1(A, B)` (for a role A, a user B) holds if any of the following cases apply:\n  (1) B relates via 'direct role' to A;\n  (2) B relates via 'temp role' to A.\nDirection note (owl:inverseOf + rdfs:subPropertyOf union): head arguments of `inv1(A, B)` are reversed (permutation [1, 0]) relative to the underlying background relation(s).",
              "direction_note": "Direction note (owl:inverseOf + rdfs:subPropertyOf union): head arguments of `inv1(A, B)` are reversed (permutation [1, 0]) relative to the underlying background relation(s).",
              "artifact_warning": null
            }
          ]
        },
        "predicate_only": {
          "program": "inverse_role(A, B) :- direct_role(B, A).\ninverse_role(A, B) :- temp_role(B, A).\ncan_access(A, B) :- inverse_role(C, A), write_perm(C, B).\ncan_access(A, B) :- inverse_role(C, A), read_perm(C, B).",
          "clauses": [
            "inverse_role(A, B) :- direct_role(B, A).",
            "inverse_role(A, B) :- temp_role(B, A).",
            "can_access(A, B) :- inverse_role(C, A), write_perm(C, B).",
            "can_access(A, B) :- inverse_role(C, A), read_perm(C, B)."
          ],
          "pred_map": {
            "inv1": "inverse_role"
          },
          "clause_var_maps": [
            {
              "A": "A",
              "B": "B"
            },
            {
              "A": "A",
              "B": "B"
            },
            {
              "A": "A",
              "B": "B",
              "C": "C"
            },
            {
              "A": "A",
              "B": "B",
              "C": "C"
            }
          ],
          "glosses": [
            {
              "key": "inverse_role",
              "signature": "inverse_role(A, B)",
              "owl_correspondence": "owl:inverseOf + rdfs:subPropertyOf union",
              "nameability_verdict": "coherent",
              "logical_english": "The relation `inverse_role(A, B)` (for a role A, a user B) holds if any of the following cases apply:\n  (1) B relates via 'direct role' to A;\n  (2) B relates via 'temp role' to A.\nDirection note (owl:inverseOf + rdfs:subPropertyOf union): head arguments of `inverse_role(A, B)` are reversed (permutation [1, 0]) relative to the underlying background relation(s).",
              "direction_note": "Direction note (owl:inverseOf + rdfs:subPropertyOf union): head arguments of `inverse_role(A, B)` are reversed (permutation [1, 0]) relative to the underlying background relation(s).",
              "artifact_warning": null
            }
          ]
        },
        "neuro_symbolic": {
          "program": "role_user(Role, User) :- direct_role(User, Role).\nrole_user(Role, User) :- temp_role(User, Role).\ncan_access(User, Resource) :- role_user(Role, User), write_perm(Role, Resource).\ncan_access(User, Resource) :- role_user(Role, User), read_perm(Role, Resource).",
          "clauses": [
            "role_user(Role, User) :- direct_role(User, Role).",
            "role_user(Role, User) :- temp_role(User, Role).",
            "can_access(User, Resource) :- role_user(Role, User), write_perm(Role, Resource).",
            "can_access(User, Resource) :- role_user(Role, User), read_perm(Role, Resource)."
          ],
          "pred_map": {
            "inv1": "role_user"
          },
          "clause_var_maps": [
            {
              "A": "Role",
              "B": "User"
            },
            {
              "A": "Role",
              "B": "User"
            },
            {
              "A": "User",
              "B": "Resource",
              "C": "Role"
            },
            {
              "A": "User",
              "B": "Resource",
              "C": "Role"
            }
          ],
          "glosses": [
            {
              "key": "role_user",
              "signature": "role_user(Role, User)",
              "owl_correspondence": "owl:inverseOf + rdfs:subPropertyOf union",
              "nameability_verdict": "coherent",
              "logical_english": "The relation `role_user(Role, User)` (for a role Role, a user User) holds if any of the following cases apply:\n  (1) User relates via 'direct role' to Role;\n  (2) User relates via 'temp role' to Role.\nDirection note (owl:inverseOf + rdfs:subPropertyOf union): head arguments of `role_user(Role, User)` are reversed (permutation [1, 0]) relative to the underlying background relation(s).",
              "direction_note": "Direction note (owl:inverseOf + rdfs:subPropertyOf union): head arguments of `role_user(Role, User)` are reversed (permutation [1, 0]) relative to the underlying background relation(s).",
              "artifact_warning": null
            }
          ]
        },
        "neuro_symbolic_le": {
          "program": "role_user(Role, User) :- direct_role(User, Role).\nrole_user(Role, User) :- temp_role(User, Role).\ncan_access(User, Resource) :- role_user(Role, User), write_perm(Role, Resource).\ncan_access(User, Resource) :- role_user(Role, User), read_perm(Role, Resource).",
          "clauses": [
            "role_user(Role, User) :- direct_role(User, Role).",
            "role_user(Role, User) :- temp_role(User, Role).",
            "can_access(User, Resource) :- role_user(Role, User), write_perm(Role, Resource).",
            "can_access(User, Resource) :- role_user(Role, User), read_perm(Role, Resource)."
          ],
          "pred_map": {
            "inv1": "role_user"
          },
          "clause_var_maps": [
            {
              "A": "Role",
              "B": "User"
            },
            {
              "A": "Role",
              "B": "User"
            },
            {
              "A": "User",
              "B": "Resource",
              "C": "Role"
            },
            {
              "A": "User",
              "B": "Resource",
              "C": "Role"
            }
          ],
          "glosses": [
            {
              "key": "role_user",
              "signature": "role_user(Role, User)",
              "owl_correspondence": "owl:inverseOf + rdfs:subPropertyOf union",
              "nameability_verdict": "coherent",
              "logical_english": "The relation `role_user(Role, User)` (for a role Role, a user User) holds if any of the following cases apply:\n  (1) User relates via 'direct role' to Role;\n  (2) User relates via 'temp role' to Role.\nDirection note (owl:inverseOf + rdfs:subPropertyOf union): head arguments of `role_user(Role, User)` are reversed (permutation [1, 0]) relative to the underlying background relation(s).",
              "direction_note": "Direction note (owl:inverseOf + rdfs:subPropertyOf union): head arguments of `role_user(Role, User)` are reversed (permutation [1, 0]) relative to the underlying background relation(s).",
              "artifact_warning": null
            }
          ]
        }
      }
    },
    {
      "id": "qp_vendor",
      "source_id": "popper_pi/db_vendor_supply_double_pi",
      "title": "Vendor Supply Chain",
      "domain": "Supply Chain",
      "facts": "primary_vendor(acme, alpha).\nbackup_vendor(globex, beta).\nmanufactures(alpha, bolt).\ndistributes(beta, sensor).\nmanufactures(gamma, valve).",
      "fact_glossary": "`primary_vendor(Client, Vendor)` / `backup_vendor(Client, Vendor)`: Client buys from Vendor. `manufactures(Vendor, Item)` / `distributes(Vendor, Item)`: Vendor supplies Item.",
      "options": [
        {
          "query": "can_source(globex, sensor)",
          "is_correct": true
        },
        {
          "query": "can_source(sensor, globex)",
          "is_correct": false
        },
        {
          "query": "can_source(beta, sensor)",
          "is_correct": false
        },
        {
          "query": "can_source(acme, sensor)",
          "is_correct": false
        }
      ],
      "explanation": "The helper relates `(Vendor, Client)` in reversed order relative to `backup_vendor(Client, Vendor)`. Because `backup_vendor(globex, beta)` and `distributes(beta, sensor)` hold, `can_source(globex, sensor)` succeeds.",
      "variants": {
        "raw_ilp": {
          "program": "inv1(A, B) :- backup_vendor(B, A).\ninv1(A, B) :- primary_vendor(B, A).\ncan_source(A, B) :- manufactures(C, B), inv1(C, A).\ncan_source(A, B) :- inv1(C, A), distributes(C, B).",
          "clauses": [
            "inv1(A, B) :- backup_vendor(B, A).",
            "inv1(A, B) :- primary_vendor(B, A).",
            "can_source(A, B) :- manufactures(C, B), inv1(C, A).",
            "can_source(A, B) :- inv1(C, A), distributes(C, B)."
          ],
          "pred_map": {
            "inv1": "inv1"
          },
          "clause_var_maps": [
            {
              "A": "A",
              "B": "B"
            },
            {
              "A": "A",
              "B": "B"
            },
            {
              "A": "A",
              "B": "B",
              "C": "C"
            },
            {
              "A": "A",
              "B": "B",
              "C": "C"
            }
          ],
          "glosses": [
            {
              "key": "inv1",
              "signature": "inv1(A, B)",
              "owl_correspondence": "owl:inverseOf + rdfs:subPropertyOf union",
              "nameability_verdict": "coherent",
              "logical_english": "The relation `inv1(A, B)` (for a vendor A, a client B) holds if any of the following cases apply:\n  (1) B relates via 'backup vendor' to A;\n  (2) B relates via 'primary vendor' to A.\nDirection note (owl:inverseOf + rdfs:subPropertyOf union): head arguments of `inv1(A, B)` are reversed (permutation [1, 0]) relative to the underlying background relation(s).",
              "direction_note": "Direction note (owl:inverseOf + rdfs:subPropertyOf union): head arguments of `inv1(A, B)` are reversed (permutation [1, 0]) relative to the underlying background relation(s).",
              "artifact_warning": null
            }
          ]
        },
        "predicate_only": {
          "program": "is_vendor(A, B) :- backup_vendor(B, A).\nis_vendor(A, B) :- primary_vendor(B, A).\ncan_source(A, B) :- manufactures(C, B), is_vendor(C, A).\ncan_source(A, B) :- is_vendor(C, A), distributes(C, B).",
          "clauses": [
            "is_vendor(A, B) :- backup_vendor(B, A).",
            "is_vendor(A, B) :- primary_vendor(B, A).",
            "can_source(A, B) :- manufactures(C, B), is_vendor(C, A).",
            "can_source(A, B) :- is_vendor(C, A), distributes(C, B)."
          ],
          "pred_map": {
            "inv1": "is_vendor"
          },
          "clause_var_maps": [
            {
              "A": "A",
              "B": "B"
            },
            {
              "A": "A",
              "B": "B"
            },
            {
              "A": "A",
              "B": "B",
              "C": "C"
            },
            {
              "A": "A",
              "B": "B",
              "C": "C"
            }
          ],
          "glosses": [
            {
              "key": "is_vendor",
              "signature": "is_vendor(A, B)",
              "owl_correspondence": "owl:inverseOf + rdfs:subPropertyOf union",
              "nameability_verdict": "coherent",
              "logical_english": "The relation `is_vendor(A, B)` (for a vendor A, a client B) holds if any of the following cases apply:\n  (1) B relates via 'backup vendor' to A;\n  (2) B relates via 'primary vendor' to A.\nDirection note (owl:inverseOf + rdfs:subPropertyOf union): head arguments of `is_vendor(A, B)` are reversed (permutation [1, 0]) relative to the underlying background relation(s).",
              "direction_note": "Direction note (owl:inverseOf + rdfs:subPropertyOf union): head arguments of `is_vendor(A, B)` are reversed (permutation [1, 0]) relative to the underlying background relation(s).",
              "artifact_warning": null
            }
          ]
        },
        "neuro_symbolic": {
          "program": "vendor_client(Vendor, Client) :- backup_vendor(Client, Vendor).\nvendor_client(Vendor, Client) :- primary_vendor(Client, Vendor).\ncan_source(Client, Item) :- manufactures(Vendor, Item), vendor_client(Vendor, Client).\ncan_source(Client, Item) :- vendor_client(Vendor, Client), distributes(Vendor, Item).",
          "clauses": [
            "vendor_client(Vendor, Client) :- backup_vendor(Client, Vendor).",
            "vendor_client(Vendor, Client) :- primary_vendor(Client, Vendor).",
            "can_source(Client, Item) :- manufactures(Vendor, Item), vendor_client(Vendor, Client).",
            "can_source(Client, Item) :- vendor_client(Vendor, Client), distributes(Vendor, Item)."
          ],
          "pred_map": {
            "inv1": "vendor_client"
          },
          "clause_var_maps": [
            {
              "A": "Vendor",
              "B": "Client"
            },
            {
              "A": "Vendor",
              "B": "Client"
            },
            {
              "A": "Client",
              "B": "Item",
              "C": "Vendor"
            },
            {
              "A": "Client",
              "B": "Item",
              "C": "Vendor"
            }
          ],
          "glosses": [
            {
              "key": "vendor_client",
              "signature": "vendor_client(Vendor, Client)",
              "owl_correspondence": "owl:inverseOf + rdfs:subPropertyOf union",
              "nameability_verdict": "coherent",
              "logical_english": "The relation `vendor_client(Vendor, Client)` (for a vendor Vendor, a client Client) holds if any of the following cases apply:\n  (1) Client relates via 'backup vendor' to Vendor;\n  (2) Client relates via 'primary vendor' to Vendor.\nDirection note (owl:inverseOf + rdfs:subPropertyOf union): head arguments of `vendor_client(Vendor, Client)` are reversed (permutation [1, 0]) relative to the underlying background relation(s).",
              "direction_note": "Direction note (owl:inverseOf + rdfs:subPropertyOf union): head arguments of `vendor_client(Vendor, Client)` are reversed (permutation [1, 0]) relative to the underlying background relation(s).",
              "artifact_warning": null
            }
          ]
        },
        "neuro_symbolic_le": {
          "program": "vendor_client(Vendor, Client) :- backup_vendor(Client, Vendor).\nvendor_client(Vendor, Client) :- primary_vendor(Client, Vendor).\ncan_source(Client, Item) :- manufactures(Vendor, Item), vendor_client(Vendor, Client).\ncan_source(Client, Item) :- vendor_client(Vendor, Client), distributes(Vendor, Item).",
          "clauses": [
            "vendor_client(Vendor, Client) :- backup_vendor(Client, Vendor).",
            "vendor_client(Vendor, Client) :- primary_vendor(Client, Vendor).",
            "can_source(Client, Item) :- manufactures(Vendor, Item), vendor_client(Vendor, Client).",
            "can_source(Client, Item) :- vendor_client(Vendor, Client), distributes(Vendor, Item)."
          ],
          "pred_map": {
            "inv1": "vendor_client"
          },
          "clause_var_maps": [
            {
              "A": "Vendor",
              "B": "Client"
            },
            {
              "A": "Vendor",
              "B": "Client"
            },
            {
              "A": "Client",
              "B": "Item",
              "C": "Vendor"
            },
            {
              "A": "Client",
              "B": "Item",
              "C": "Vendor"
            }
          ],
          "glosses": [
            {
              "key": "vendor_client",
              "signature": "vendor_client(Vendor, Client)",
              "owl_correspondence": "owl:inverseOf + rdfs:subPropertyOf union",
              "nameability_verdict": "coherent",
              "logical_english": "The relation `vendor_client(Vendor, Client)` (for a vendor Vendor, a client Client) holds if any of the following cases apply:\n  (1) Client relates via 'backup vendor' to Vendor;\n  (2) Client relates via 'primary vendor' to Vendor.\nDirection note (owl:inverseOf + rdfs:subPropertyOf union): head arguments of `vendor_client(Vendor, Client)` are reversed (permutation [1, 0]) relative to the underlying background relation(s).",
              "direction_note": "Direction note (owl:inverseOf + rdfs:subPropertyOf union): head arguments of `vendor_client(Vendor, Client)` are reversed (permutation [1, 0]) relative to the underlying background relation(s).",
              "artifact_warning": null
            }
          ]
        }
      }
    },
    {
      "id": "qp_trade",
      "source_id": "popper_pi/db_trade_chain_ternary",
      "title": "Two-Step Ownership Transfer",
      "domain": "Commerce (Ternary)",
      "facts": "sold(alice, bob, guitar).\ngifted(bob, carol, guitar).\nsold(dave, eve, camera).\ngifted(frank, dave, watch).",
      "fact_glossary": "`sold(Seller, Buyer, Item)` and `gifted(Giver, Receiver, Item)`: Item moved from arg 1 to arg 2.",
      "options": [
        {
          "query": "transferred_twice(alice, carol, guitar)",
          "is_correct": true
        },
        {
          "query": "transferred_twice(carol, alice, guitar)",
          "is_correct": false
        },
        {
          "query": "transferred_twice(alice, bob, guitar)",
          "is_correct": false
        },
        {
          "query": "transferred_twice(dave, eve, camera)",
          "is_correct": false
        }
      ],
      "explanation": "Popper flipped the first two slots of the ternary helper (`Receiver, Sender, Item`), then joined them back in `transferred_twice`: guitar moved `alice -> bob -> carol`, so `transferred_twice(alice, carol, guitar)` succeeds.",
      "variants": {
        "raw_ilp": {
          "program": "inv1(A, B, C) :- gifted(B, A, C).\ninv1(A, B, C) :- sold(B, A, C).\ntransferred_twice(A, B, C) :- inv1(D, A, C), inv1(B, D, C).",
          "clauses": [
            "inv1(A, B, C) :- gifted(B, A, C).",
            "inv1(A, B, C) :- sold(B, A, C).",
            "transferred_twice(A, B, C) :- inv1(D, A, C), inv1(B, D, C)."
          ],
          "pred_map": {
            "inv1": "inv1"
          },
          "clause_var_maps": [
            {
              "A": "A",
              "B": "B",
              "C": "C"
            },
            {
              "A": "A",
              "B": "B",
              "C": "C"
            },
            {
              "A": "A",
              "B": "B",
              "C": "C",
              "D": "D"
            }
          ],
          "glosses": [
            {
              "key": "inv1",
              "signature": "inv1(A, B, C)",
              "owl_correspondence": "Reified n-ary event union (swapped roles)",
              "nameability_verdict": "coherent",
              "logical_english": "The relation `inv1(A, B, C)` (for a person A, a person B, an item C) holds if any of the following cases apply:\n  (1) relation 'gifted' holds for ordered arguments (B, A, C);\n  (2) relation 'sold' holds for ordered arguments (B, A, C).\nDirection note (Reified n-ary event union (swapped roles)): head arguments of `inv1(A, B, C)` are reversed (permutation [1, 0, 2]) relative to the underlying background relation(s).",
              "direction_note": "Direction note (Reified n-ary event union (swapped roles)): head arguments of `inv1(A, B, C)` are reversed (permutation [1, 0, 2]) relative to the underlying background relation(s).",
              "artifact_warning": null
            }
          ]
        },
        "predicate_only": {
          "program": "is_gifted_or_sold(A, B, C) :- gifted(B, A, C).\nis_gifted_or_sold(A, B, C) :- sold(B, A, C).\ntransferred_twice(A, B, C) :- is_gifted_or_sold(D, A, C), is_gifted_or_sold(B, D, C).",
          "clauses": [
            "is_gifted_or_sold(A, B, C) :- gifted(B, A, C).",
            "is_gifted_or_sold(A, B, C) :- sold(B, A, C).",
            "transferred_twice(A, B, C) :- is_gifted_or_sold(D, A, C), is_gifted_or_sold(B, D, C)."
          ],
          "pred_map": {
            "inv1": "is_gifted_or_sold"
          },
          "clause_var_maps": [
            {
              "A": "A",
              "B": "B",
              "C": "C"
            },
            {
              "A": "A",
              "B": "B",
              "C": "C"
            },
            {
              "A": "A",
              "B": "B",
              "C": "C",
              "D": "D"
            }
          ],
          "glosses": [
            {
              "key": "is_gifted_or_sold",
              "signature": "is_gifted_or_sold(A, B, C)",
              "owl_correspondence": "Reified n-ary event union (swapped roles)",
              "nameability_verdict": "coherent",
              "logical_english": "The relation `is_gifted_or_sold(A, B, C)` (for a person A, a person B, an item C) holds if any of the following cases apply:\n  (1) relation 'gifted' holds for ordered arguments (B, A, C);\n  (2) relation 'sold' holds for ordered arguments (B, A, C).\nDirection note (Reified n-ary event union (swapped roles)): head arguments of `is_gifted_or_sold(A, B, C)` are reversed (permutation [1, 0, 2]) relative to the underlying background relation(s).",
              "direction_note": "Direction note (Reified n-ary event union (swapped roles)): head arguments of `is_gifted_or_sold(A, B, C)` are reversed (permutation [1, 0, 2]) relative to the underlying background relation(s).",
              "artifact_warning": null
            }
          ]
        },
        "neuro_symbolic": {
          "program": "person2_person1_item_person_person_gifted_or_sold(Person2, Person1, Item) :- gifted(Person1, Person2, Item).\nperson2_person1_item_person_person_gifted_or_sold(Person2, Person1, Item) :- sold(Person1, Person2, Item).\ntransferred_twice(Person1, Person2, Item) :- person2_person1_item_person_person_gifted_or_sold(IntermediatePerson, Person1, Item), person2_person1_item_person_person_gifted_or_sold(Person2, IntermediatePerson, Item).",
          "clauses": [
            "person2_person1_item_person_person_gifted_or_sold(Person2, Person1, Item) :- gifted(Person1, Person2, Item).",
            "person2_person1_item_person_person_gifted_or_sold(Person2, Person1, Item) :- sold(Person1, Person2, Item).",
            "transferred_twice(Person1, Person2, Item) :- person2_person1_item_person_person_gifted_or_sold(IntermediatePerson, Person1, Item), person2_person1_item_person_person_gifted_or_sold(Person2, IntermediatePerson, Item)."
          ],
          "pred_map": {
            "inv1": "person2_person1_item_person_person_gifted_or_sold"
          },
          "clause_var_maps": [
            {
              "A": "Person2",
              "B": "Person1",
              "C": "Item"
            },
            {
              "A": "Person2",
              "B": "Person1",
              "C": "Item"
            },
            {
              "A": "Person1",
              "B": "Person2",
              "C": "Item",
              "D": "IntermediatePerson"
            }
          ],
          "glosses": [
            {
              "key": "person2_person1_item_person_person_gifted_or_sold",
              "signature": "person2_person1_item_person_person_gifted_or_sold(Person2, Person1, Item)",
              "owl_correspondence": "Reified n-ary event union (swapped roles)",
              "nameability_verdict": "coherent",
              "logical_english": "The relation `person2_person1_item_person_person_gifted_or_sold(Person2, Person1, Item)` (for a person Person2, a person Person1, an item Item) holds if any of the following cases apply:\n  (1) relation 'gifted' holds for ordered arguments (Person1, Person2, Item);\n  (2) relation 'sold' holds for ordered arguments (Person1, Person2, Item).\nDirection note (Reified n-ary event union (swapped roles)): head arguments of `person2_person1_item_person_person_gifted_or_sold(Person2, Person1, Item)` are reversed (permutation [1, 0, 2]) relative to the underlying background relation(s).",
              "direction_note": "Direction note (Reified n-ary event union (swapped roles)): head arguments of `person2_person1_item_person_person_gifted_or_sold(Person2, Person1, Item)` are reversed (permutation [1, 0, 2]) relative to the underlying background relation(s).",
              "artifact_warning": null
            }
          ]
        },
        "neuro_symbolic_le": {
          "program": "person2_person1_item_person_person_gifted_or_sold(Person2, Person1, Item) :- gifted(Person1, Person2, Item).\nperson2_person1_item_person_person_gifted_or_sold(Person2, Person1, Item) :- sold(Person1, Person2, Item).\ntransferred_twice(Person1, Person2, Item) :- person2_person1_item_person_person_gifted_or_sold(IntermediatePerson, Person1, Item), person2_person1_item_person_person_gifted_or_sold(Person2, IntermediatePerson, Item).",
          "clauses": [
            "person2_person1_item_person_person_gifted_or_sold(Person2, Person1, Item) :- gifted(Person1, Person2, Item).",
            "person2_person1_item_person_person_gifted_or_sold(Person2, Person1, Item) :- sold(Person1, Person2, Item).",
            "transferred_twice(Person1, Person2, Item) :- person2_person1_item_person_person_gifted_or_sold(IntermediatePerson, Person1, Item), person2_person1_item_person_person_gifted_or_sold(Person2, IntermediatePerson, Item)."
          ],
          "pred_map": {
            "inv1": "person2_person1_item_person_person_gifted_or_sold"
          },
          "clause_var_maps": [
            {
              "A": "Person2",
              "B": "Person1",
              "C": "Item"
            },
            {
              "A": "Person2",
              "B": "Person1",
              "C": "Item"
            },
            {
              "A": "Person1",
              "B": "Person2",
              "C": "Item",
              "D": "IntermediatePerson"
            }
          ],
          "glosses": [
            {
              "key": "person2_person1_item_person_person_gifted_or_sold",
              "signature": "person2_person1_item_person_person_gifted_or_sold(Person2, Person1, Item)",
              "owl_correspondence": "Reified n-ary event union (swapped roles)",
              "nameability_verdict": "coherent",
              "logical_english": "The relation `person2_person1_item_person_person_gifted_or_sold(Person2, Person1, Item)` (for a person Person2, a person Person1, an item Item) holds if any of the following cases apply:\n  (1) relation 'gifted' holds for ordered arguments (Person1, Person2, Item);\n  (2) relation 'sold' holds for ordered arguments (Person1, Person2, Item).\nDirection note (Reified n-ary event union (swapped roles)): head arguments of `person2_person1_item_person_person_gifted_or_sold(Person2, Person1, Item)` are reversed (permutation [1, 0, 2]) relative to the underlying background relation(s).",
              "direction_note": "Direction note (Reified n-ary event union (swapped roles)): head arguments of `person2_person1_item_person_person_gifted_or_sold(Person2, Person1, Item)` are reversed (permutation [1, 0, 2]) relative to the underlying background relation(s).",
              "artifact_warning": null
            }
          ]
        }
      }
    },
    {
      "id": "qp_three_hop",
      "source_id": "popper_pi/artifact_flat_rule_split_graph",
      "title": "Directed 3-Hop Graph Path",
      "domain": "Directed Graphs",
      "facts": "edge(n1, n2).\nedge(n2, n3).\nedge(n3, n4).\nedge(n4, n2).\nedge(n5, n1).",
      "fact_glossary": "`edge(From, To)`: directed edge from From to To.",
      "options": [
        {
          "query": "valid_three_hop(n1, n4)",
          "is_correct": true
        },
        {
          "query": "valid_three_hop(n4, n1)",
          "is_correct": false
        },
        {
          "query": "valid_three_hop(n1, n3)",
          "is_correct": false
        },
        {
          "query": "valid_three_hop(n5, n2)",
          "is_correct": false
        }
      ],
      "explanation": "The helper computes a reversed 2-hop edge `(EndNode, StartNode)`, and `valid_three_hop` prepends one forward edge: `n1 -> n2 -> n3 -> n4` is 3 hops (`valid_three_hop(n1, n4)`). (Note that `predicate_only` misleadingly named the helper `three_hop_cycle`!)",
      "variants": {
        "raw_ilp": {
          "program": "inv1(A, B) :- edge(B, C), edge(C, A).\nvalid_three_hop(A, B) :- edge(A, C), inv1(B, C).",
          "clauses": [
            "inv1(A, B) :- edge(B, C), edge(C, A).",
            "valid_three_hop(A, B) :- edge(A, C), inv1(B, C)."
          ],
          "pred_map": {
            "inv1": "inv1"
          },
          "clause_var_maps": [
            {
              "A": "A",
              "B": "B",
              "C": "C"
            },
            {
              "A": "A",
              "B": "B",
              "C": "C"
            }
          ],
          "glosses": [
            {
              "key": "inv1",
              "signature": "inv1(A, B)",
              "owl_correspondence": "owl:inverseOf + owl:propertyChainAxiom",
              "nameability_verdict": "coherent",
              "logical_english": "The relation `inv1(A, B)` (for a node A, a node B) holds if there exists a node C such that B relates via 'edge' to C and C relates via 'edge' to A.\nDirection note (owl:inverseOf + owl:propertyChainAxiom): head arguments of `inv1(A, B)` are reversed (permutation [1, 0]) relative to the underlying background relation(s).",
              "direction_note": "Direction note (owl:inverseOf + owl:propertyChainAxiom): head arguments of `inv1(A, B)` are reversed (permutation [1, 0]) relative to the underlying background relation(s).",
              "artifact_warning": null
            }
          ]
        },
        "predicate_only": {
          "program": "three_hop_cycle(A, B) :- edge(B, C), edge(C, A).\nvalid_three_hop(A, B) :- edge(A, C), three_hop_cycle(B, C).",
          "clauses": [
            "three_hop_cycle(A, B) :- edge(B, C), edge(C, A).",
            "valid_three_hop(A, B) :- edge(A, C), three_hop_cycle(B, C)."
          ],
          "pred_map": {
            "inv1": "three_hop_cycle"
          },
          "clause_var_maps": [
            {
              "A": "A",
              "B": "B",
              "C": "C"
            },
            {
              "A": "A",
              "B": "B",
              "C": "C"
            }
          ],
          "glosses": [
            {
              "key": "three_hop_cycle",
              "signature": "three_hop_cycle(A, B)",
              "owl_correspondence": "owl:inverseOf + owl:propertyChainAxiom",
              "nameability_verdict": "coherent",
              "logical_english": "The relation `three_hop_cycle(A, B)` (for a node A, a node B) holds if there exists a node C such that B relates via 'edge' to C and C relates via 'edge' to A.\nDirection note (owl:inverseOf + owl:propertyChainAxiom): head arguments of `three_hop_cycle(A, B)` are reversed (permutation [1, 0]) relative to the underlying background relation(s).",
              "direction_note": "Direction note (owl:inverseOf + owl:propertyChainAxiom): head arguments of `three_hop_cycle(A, B)` are reversed (permutation [1, 0]) relative to the underlying background relation(s).",
              "artifact_warning": null
            }
          ]
        },
        "neuro_symbolic": {
          "program": "end_node_start_node_from_to_two_hop_edge(EndNode, StartNode) :- edge(StartNode, IntermediateNode), edge(IntermediateNode, EndNode).\nvalid_three_hop(StartNode, EndNode) :- edge(StartNode, IntermediateNode), end_node_start_node_from_to_two_hop_edge(EndNode, IntermediateNode).",
          "clauses": [
            "end_node_start_node_from_to_two_hop_edge(EndNode, StartNode) :- edge(StartNode, IntermediateNode), edge(IntermediateNode, EndNode).",
            "valid_three_hop(StartNode, EndNode) :- edge(StartNode, IntermediateNode), end_node_start_node_from_to_two_hop_edge(EndNode, IntermediateNode)."
          ],
          "pred_map": {
            "inv1": "end_node_start_node_from_to_two_hop_edge"
          },
          "clause_var_maps": [
            {
              "A": "EndNode",
              "B": "StartNode",
              "C": "IntermediateNode"
            },
            {
              "A": "StartNode",
              "B": "EndNode",
              "C": "IntermediateNode"
            }
          ],
          "glosses": [
            {
              "key": "end_node_start_node_from_to_two_hop_edge",
              "signature": "end_node_start_node_from_to_two_hop_edge(EndNode, StartNode)",
              "owl_correspondence": "owl:inverseOf + owl:propertyChainAxiom",
              "nameability_verdict": "coherent",
              "logical_english": "The relation `end_node_start_node_from_to_two_hop_edge(EndNode, StartNode)` (for a node EndNode, a node StartNode) holds if there exists a node IntermediateNode such that StartNode relates via 'edge' to IntermediateNode and IntermediateNode relates via 'edge' to EndNode.\nDirection note (owl:inverseOf + owl:propertyChainAxiom): head arguments of `end_node_start_node_from_to_two_hop_edge(EndNode, StartNode)` are reversed (permutation [1, 0]) relative to the underlying background relation(s).",
              "direction_note": "Direction note (owl:inverseOf + owl:propertyChainAxiom): head arguments of `end_node_start_node_from_to_two_hop_edge(EndNode, StartNode)` are reversed (permutation [1, 0]) relative to the underlying background relation(s).",
              "artifact_warning": null
            }
          ]
        },
        "neuro_symbolic_le": {
          "program": "end_node_start_node_from_to_two_hop_edge(EndNode, StartNode) :- edge(StartNode, IntermediateNode), edge(IntermediateNode, EndNode).\nvalid_three_hop(StartNode, EndNode) :- edge(StartNode, IntermediateNode), end_node_start_node_from_to_two_hop_edge(EndNode, IntermediateNode).",
          "clauses": [
            "end_node_start_node_from_to_two_hop_edge(EndNode, StartNode) :- edge(StartNode, IntermediateNode), edge(IntermediateNode, EndNode).",
            "valid_three_hop(StartNode, EndNode) :- edge(StartNode, IntermediateNode), end_node_start_node_from_to_two_hop_edge(EndNode, IntermediateNode)."
          ],
          "pred_map": {
            "inv1": "end_node_start_node_from_to_two_hop_edge"
          },
          "clause_var_maps": [
            {
              "A": "EndNode",
              "B": "StartNode",
              "C": "IntermediateNode"
            },
            {
              "A": "StartNode",
              "B": "EndNode",
              "C": "IntermediateNode"
            }
          ],
          "glosses": [
            {
              "key": "end_node_start_node_from_to_two_hop_edge",
              "signature": "end_node_start_node_from_to_two_hop_edge(EndNode, StartNode)",
              "owl_correspondence": "owl:inverseOf + owl:propertyChainAxiom",
              "nameability_verdict": "coherent",
              "logical_english": "The relation `end_node_start_node_from_to_two_hop_edge(EndNode, StartNode)` (for a node EndNode, a node StartNode) holds if there exists a node IntermediateNode such that StartNode relates via 'edge' to IntermediateNode and IntermediateNode relates via 'edge' to EndNode.\nDirection note (owl:inverseOf + owl:propertyChainAxiom): head arguments of `end_node_start_node_from_to_two_hop_edge(EndNode, StartNode)` are reversed (permutation [1, 0]) relative to the underlying background relation(s).",
              "direction_note": "Direction note (owl:inverseOf + owl:propertyChainAxiom): head arguments of `end_node_start_node_from_to_two_hop_edge(EndNode, StartNode)` are reversed (permutation [1, 0]) relative to the underlying background relation(s).",
              "artifact_warning": null
            }
          ]
        }
      }
    }
  ],
  "bug_spotting": [
    {
      "id": "bug_kinship",
      "source_id": "popper_pi/builtin_kinship_pi",
      "title": "Grandparent Relation",
      "domain": "Kinship",
      "specification": "`grandparent(X, Y)` must hold when `X` is a grandparent of `Y`, where `father(P, C)` and `mother(P, C)` mean `P` is a parent of `C`.",
      "options": [
        {
          "value": "clause_1",
          "label": "Clause 1 has a logic bug"
        },
        {
          "value": "clause_2",
          "label": "Clause 2 has a logic bug"
        },
        {
          "value": "clause_3",
          "label": "Clause 3 has a logic bug"
        },
        {
          "value": "no_bug",
          "label": "No bug \u2014 all clauses match the specification"
        }
      ],
      "correct_value": "clause_3",
      "explanation": "Clause 3 is buggy! Because the helper stores `(Child, Parent)` in reversed order, writing `helper(A, C), helper(C, B)` reverses `grandparent` into `grandchild`. Under `predicate_only`, `is_parent_of(A, C), is_parent_of(C, B)` hides this bug, whereas `child_parent(Grandparent, Parent)` immediately exposes it.",
      "variants": {
        "raw_ilp": {
          "program": "inv1(A, B) :- father(B, A).\ninv1(A, B) :- mother(B, A).\ngrandparent(A, B) :- inv1(A, C), inv1(C, B).",
          "clauses": [
            "inv1(A, B) :- father(B, A).",
            "inv1(A, B) :- mother(B, A).",
            "grandparent(A, B) :- inv1(A, C), inv1(C, B)."
          ],
          "pred_map": {
            "inv1": "inv1"
          },
          "glosses": [
            {
              "key": "inv1",
              "signature": "inv1(A, B)",
              "owl_correspondence": "owl:inverseOf + rdfs:subPropertyOf union",
              "nameability_verdict": "coherent",
              "logical_english": "The relation `inv1(A, B)` (for A, B) holds if any of the following cases apply:\n  (1) B relates via 'father' to A;\n  (2) B relates via 'mother' to A.\nDirection note (owl:inverseOf + rdfs:subPropertyOf union): head arguments of `inv1(A, B)` are reversed (permutation [1, 0]) relative to the underlying background relation(s).",
              "direction_note": "Direction note (owl:inverseOf + rdfs:subPropertyOf union): head arguments of `inv1(A, B)` are reversed (permutation [1, 0]) relative to the underlying background relation(s).",
              "artifact_warning": null
            }
          ]
        },
        "predicate_only": {
          "program": "is_parent_of(A, B) :- father(B, A).\nis_parent_of(A, B) :- mother(B, A).\ngrandparent(A, B) :- is_parent_of(A, C), is_parent_of(C, B).",
          "clauses": [
            "is_parent_of(A, B) :- father(B, A).",
            "is_parent_of(A, B) :- mother(B, A).",
            "grandparent(A, B) :- is_parent_of(A, C), is_parent_of(C, B)."
          ],
          "pred_map": {
            "inv1": "is_parent_of"
          },
          "glosses": [
            {
              "key": "is_parent_of",
              "signature": "is_parent_of(A, B)",
              "owl_correspondence": "owl:inverseOf + rdfs:subPropertyOf union",
              "nameability_verdict": "coherent",
              "logical_english": "The relation `is_parent_of(A, B)` (for A, B) holds if any of the following cases apply:\n  (1) B relates via 'father' to A;\n  (2) B relates via 'mother' to A.\nDirection note (owl:inverseOf + rdfs:subPropertyOf union): head arguments of `is_parent_of(A, B)` are reversed (permutation [1, 0]) relative to the underlying background relation(s).",
              "direction_note": "Direction note (owl:inverseOf + rdfs:subPropertyOf union): head arguments of `is_parent_of(A, B)` are reversed (permutation [1, 0]) relative to the underlying background relation(s).",
              "artifact_warning": null
            }
          ]
        },
        "neuro_symbolic": {
          "program": "child_parent(Child, Parent) :- father(Parent, Child).\nchild_parent(Child, Parent) :- mother(Parent, Child).\ngrandparent(Grandparent, Grandchild) :- child_parent(Grandparent, Parent), child_parent(Parent, Grandchild).",
          "clauses": [
            "child_parent(Child, Parent) :- father(Parent, Child).",
            "child_parent(Child, Parent) :- mother(Parent, Child).",
            "grandparent(Grandparent, Grandchild) :- child_parent(Grandparent, Parent), child_parent(Parent, Grandchild)."
          ],
          "pred_map": {
            "inv1": "child_parent"
          },
          "glosses": [
            {
              "key": "child_parent",
              "signature": "child_parent(Child, Parent)",
              "owl_correspondence": "owl:inverseOf + rdfs:subPropertyOf union",
              "nameability_verdict": "coherent",
              "logical_english": "The relation `child_parent(Child, Parent)` (for Child, Parent) holds if any of the following cases apply:\n  (1) Parent relates via 'father' to Child;\n  (2) Parent relates via 'mother' to Child.\nDirection note (owl:inverseOf + rdfs:subPropertyOf union): head arguments of `child_parent(Child, Parent)` are reversed (permutation [1, 0]) relative to the underlying background relation(s).",
              "direction_note": "Direction note (owl:inverseOf + rdfs:subPropertyOf union): head arguments of `child_parent(Child, Parent)` are reversed (permutation [1, 0]) relative to the underlying background relation(s).",
              "artifact_warning": null
            }
          ]
        },
        "neuro_symbolic_le": {
          "program": "child_parent(Child, Parent) :- father(Parent, Child).\nchild_parent(Child, Parent) :- mother(Parent, Child).\ngrandparent(Grandparent, Grandchild) :- child_parent(Grandparent, Parent), child_parent(Parent, Grandchild).",
          "clauses": [
            "child_parent(Child, Parent) :- father(Parent, Child).",
            "child_parent(Child, Parent) :- mother(Parent, Child).",
            "grandparent(Grandparent, Grandchild) :- child_parent(Grandparent, Parent), child_parent(Parent, Grandchild)."
          ],
          "pred_map": {
            "inv1": "child_parent"
          },
          "glosses": [
            {
              "key": "child_parent",
              "signature": "child_parent(Child, Parent)",
              "owl_correspondence": "owl:inverseOf + rdfs:subPropertyOf union",
              "nameability_verdict": "coherent",
              "logical_english": "The relation `child_parent(Child, Parent)` (for Child, Parent) holds if any of the following cases apply:\n  (1) Parent relates via 'father' to Child;\n  (2) Parent relates via 'mother' to Child.\nDirection note (owl:inverseOf + rdfs:subPropertyOf union): head arguments of `child_parent(Child, Parent)` are reversed (permutation [1, 0]) relative to the underlying background relation(s).",
              "direction_note": "Direction note (owl:inverseOf + rdfs:subPropertyOf union): head arguments of `child_parent(Child, Parent)` are reversed (permutation [1, 0]) relative to the underlying background relation(s).",
              "artifact_warning": null
            }
          ]
        }
      }
    },
    {
      "id": "bug_four_hop",
      "source_id": "popper_pi/graph_four_hop_path",
      "title": "Four-Hop Directed Path",
      "domain": "Directed Graphs",
      "specification": "`four_hop(Start, End)` must hold when there is a directed path of 4 edges from `Start` to `End`, where `edge(U, V)` is a directed edge `U -> V`.",
      "options": [
        {
          "value": "clause_1",
          "label": "Clause 1 has a logic bug"
        },
        {
          "value": "clause_2",
          "label": "Clause 2 has a logic bug"
        },
        {
          "value": "no_bug",
          "label": "No bug \u2014 all clauses match the specification"
        }
      ],
      "correct_value": "clause_2",
      "explanation": "Clause 2 is buggy! The helper takes `(EndNode, StartNode)` in reversed order, so the first subgoal must be `helper(Intermediate, Start)`\u2014swapping it to `helper(Start, Intermediate)` breaks the path chain.",
      "variants": {
        "raw_ilp": {
          "program": "inv1(A, B) :- edge(B, C), edge(C, A).\nfour_hop(A, B) :- inv1(A, C), inv1(B, C).",
          "clauses": [
            "inv1(A, B) :- edge(B, C), edge(C, A).",
            "four_hop(A, B) :- inv1(A, C), inv1(B, C)."
          ],
          "pred_map": {
            "inv1": "inv1"
          },
          "glosses": [
            {
              "key": "inv1",
              "signature": "inv1(A, B)",
              "owl_correspondence": "owl:inverseOf + owl:propertyChainAxiom",
              "nameability_verdict": "coherent",
              "logical_english": "The relation `inv1(A, B)` (for a node A, a node B) holds if there exists a node C such that B relates via 'edge' to C and C relates via 'edge' to A.\nDirection note (owl:inverseOf + owl:propertyChainAxiom): head arguments of `inv1(A, B)` are reversed (permutation [1, 0]) relative to the underlying background relation(s).",
              "direction_note": "Direction note (owl:inverseOf + owl:propertyChainAxiom): head arguments of `inv1(A, B)` are reversed (permutation [1, 0]) relative to the underlying background relation(s).",
              "artifact_warning": null
            }
          ]
        },
        "predicate_only": {
          "program": "four_hop_helper(A, B) :- edge(B, C), edge(C, A).\nfour_hop(A, B) :- four_hop_helper(A, C), four_hop_helper(B, C).",
          "clauses": [
            "four_hop_helper(A, B) :- edge(B, C), edge(C, A).",
            "four_hop(A, B) :- four_hop_helper(A, C), four_hop_helper(B, C)."
          ],
          "pred_map": {
            "inv1": "four_hop_helper"
          },
          "glosses": [
            {
              "key": "four_hop_helper",
              "signature": "four_hop_helper(A, B)",
              "owl_correspondence": "owl:inverseOf + owl:propertyChainAxiom",
              "nameability_verdict": "coherent",
              "logical_english": "The relation `four_hop_helper(A, B)` (for a node A, a node B) holds if there exists a node C such that B relates via 'edge' to C and C relates via 'edge' to A.\nDirection note (owl:inverseOf + owl:propertyChainAxiom): head arguments of `four_hop_helper(A, B)` are reversed (permutation [1, 0]) relative to the underlying background relation(s).",
              "direction_note": "Direction note (owl:inverseOf + owl:propertyChainAxiom): head arguments of `four_hop_helper(A, B)` are reversed (permutation [1, 0]) relative to the underlying background relation(s).",
              "artifact_warning": null
            }
          ]
        },
        "neuro_symbolic": {
          "program": "end_node_start_node_from_to_two_hop_edge(EndNode, StartNode) :- edge(StartNode, IntermediateNode), edge(IntermediateNode, EndNode).\nfour_hop(StartNode, EndNode) :- end_node_start_node_from_to_two_hop_edge(StartNode, IntermediateNode), end_node_start_node_from_to_two_hop_edge(EndNode, IntermediateNode).",
          "clauses": [
            "end_node_start_node_from_to_two_hop_edge(EndNode, StartNode) :- edge(StartNode, IntermediateNode), edge(IntermediateNode, EndNode).",
            "four_hop(StartNode, EndNode) :- end_node_start_node_from_to_two_hop_edge(StartNode, IntermediateNode), end_node_start_node_from_to_two_hop_edge(EndNode, IntermediateNode)."
          ],
          "pred_map": {
            "inv1": "end_node_start_node_from_to_two_hop_edge"
          },
          "glosses": [
            {
              "key": "end_node_start_node_from_to_two_hop_edge",
              "signature": "end_node_start_node_from_to_two_hop_edge(EndNode, StartNode)",
              "owl_correspondence": "owl:inverseOf + owl:propertyChainAxiom",
              "nameability_verdict": "coherent",
              "logical_english": "The relation `end_node_start_node_from_to_two_hop_edge(EndNode, StartNode)` (for a node EndNode, a node StartNode) holds if there exists a node IntermediateNode such that StartNode relates via 'edge' to IntermediateNode and IntermediateNode relates via 'edge' to EndNode.\nDirection note (owl:inverseOf + owl:propertyChainAxiom): head arguments of `end_node_start_node_from_to_two_hop_edge(EndNode, StartNode)` are reversed (permutation [1, 0]) relative to the underlying background relation(s).",
              "direction_note": "Direction note (owl:inverseOf + owl:propertyChainAxiom): head arguments of `end_node_start_node_from_to_two_hop_edge(EndNode, StartNode)` are reversed (permutation [1, 0]) relative to the underlying background relation(s).",
              "artifact_warning": null
            }
          ]
        },
        "neuro_symbolic_le": {
          "program": "end_node_start_node_from_to_two_hop_edge(EndNode, StartNode) :- edge(StartNode, IntermediateNode), edge(IntermediateNode, EndNode).\nfour_hop(StartNode, EndNode) :- end_node_start_node_from_to_two_hop_edge(StartNode, IntermediateNode), end_node_start_node_from_to_two_hop_edge(EndNode, IntermediateNode).",
          "clauses": [
            "end_node_start_node_from_to_two_hop_edge(EndNode, StartNode) :- edge(StartNode, IntermediateNode), edge(IntermediateNode, EndNode).",
            "four_hop(StartNode, EndNode) :- end_node_start_node_from_to_two_hop_edge(StartNode, IntermediateNode), end_node_start_node_from_to_two_hop_edge(EndNode, IntermediateNode)."
          ],
          "pred_map": {
            "inv1": "end_node_start_node_from_to_two_hop_edge"
          },
          "glosses": [
            {
              "key": "end_node_start_node_from_to_two_hop_edge",
              "signature": "end_node_start_node_from_to_two_hop_edge(EndNode, StartNode)",
              "owl_correspondence": "owl:inverseOf + owl:propertyChainAxiom",
              "nameability_verdict": "coherent",
              "logical_english": "The relation `end_node_start_node_from_to_two_hop_edge(EndNode, StartNode)` (for a node EndNode, a node StartNode) holds if there exists a node IntermediateNode such that StartNode relates via 'edge' to IntermediateNode and IntermediateNode relates via 'edge' to EndNode.\nDirection note (owl:inverseOf + owl:propertyChainAxiom): head arguments of `end_node_start_node_from_to_two_hop_edge(EndNode, StartNode)` are reversed (permutation [1, 0]) relative to the underlying background relation(s).",
              "direction_note": "Direction note (owl:inverseOf + owl:propertyChainAxiom): head arguments of `end_node_start_node_from_to_two_hop_edge(EndNode, StartNode)` are reversed (permutation [1, 0]) relative to the underlying background relation(s).",
              "artifact_warning": null
            }
          ]
        }
      }
    },
    {
      "id": "bug_robot_diag",
      "source_id": "popper_pi/robot_double_diagonal",
      "title": "Double Diagonal Robot Move",
      "domain": "Grid / Robotics",
      "specification": "`two_diagonals(Start, End)` must hold when a robot moves diagonally right-then-up twice from `Start` to `End`, where `move_right(S1, S2)` moves one step right and `move_up(S1, S2)` moves one step up.",
      "options": [
        {
          "value": "clause_1",
          "label": "Clause 1 has a logic bug"
        },
        {
          "value": "clause_2",
          "label": "Clause 2 has a logic bug"
        },
        {
          "value": "no_bug",
          "label": "No bug \u2014 all clauses match the specification"
        }
      ],
      "correct_value": "clause_2",
      "explanation": "Clause 2 is buggy! `move_up` has its arguments swapped (`move_up(End, Mid)` instead of `move_up(Mid, End)`), moving down instead of up.",
      "variants": {
        "raw_ilp": {
          "program": "two_diagonals(A, B) :- inv1(A, C), inv1(C, B).\ninv1(A, B) :- move_up(B, C), move_right(A, C).",
          "clauses": [
            "two_diagonals(A, B) :- inv1(A, C), inv1(C, B).",
            "inv1(A, B) :- move_up(B, C), move_right(A, C)."
          ],
          "pred_map": {
            "inv1": "inv1"
          },
          "glosses": [
            {
              "key": "inv1",
              "signature": "inv1(A, B)",
              "owl_correspondence": "owl:propertyChainAxiom (composition)",
              "nameability_verdict": "coherent",
              "logical_english": "The relation `inv1(A, B)` (for a state A, a state B) holds if there exists a state C such that B relates via 'move up' to C and A relates via 'move right' to C.",
              "direction_note": null,
              "artifact_warning": null
            }
          ]
        },
        "predicate_only": {
          "program": "two_diagonals(A, B) :- move_up_and_right(A, C), move_up_and_right(C, B).\nmove_up_and_right(A, B) :- move_up(B, C), move_right(A, C).",
          "clauses": [
            "two_diagonals(A, B) :- move_up_and_right(A, C), move_up_and_right(C, B).",
            "move_up_and_right(A, B) :- move_up(B, C), move_right(A, C)."
          ],
          "pred_map": {
            "inv1": "move_up_and_right"
          },
          "glosses": [
            {
              "key": "move_up_and_right",
              "signature": "move_up_and_right(A, B)",
              "owl_correspondence": "owl:propertyChainAxiom (composition)",
              "nameability_verdict": "coherent",
              "logical_english": "The relation `move_up_and_right(A, B)` (for a state A, a state B) holds if there exists a state C such that B relates via 'move up' to C and A relates via 'move right' to C.",
              "direction_note": null,
              "artifact_warning": null
            }
          ]
        },
        "neuro_symbolic": {
          "program": "two_diagonals(State1, State2) :- from_state_to_state_move_right_up(State1, IntermediateState), from_state_to_state_move_right_up(IntermediateState, State2).\nfrom_state_to_state_move_right_up(State1, State2) :- move_up(State2, IntermediateState), move_right(State1, IntermediateState).",
          "clauses": [
            "two_diagonals(State1, State2) :- from_state_to_state_move_right_up(State1, IntermediateState), from_state_to_state_move_right_up(IntermediateState, State2).",
            "from_state_to_state_move_right_up(State1, State2) :- move_up(State2, IntermediateState), move_right(State1, IntermediateState)."
          ],
          "pred_map": {
            "inv1": "from_state_to_state_move_right_up"
          },
          "glosses": [
            {
              "key": "from_state_to_state_move_right_up",
              "signature": "from_state_to_state_move_right_up(State1, State2)",
              "owl_correspondence": "owl:propertyChainAxiom (composition)",
              "nameability_verdict": "coherent",
              "logical_english": "The relation `from_state_to_state_move_right_up(State1, State2)` (for a state State1, a state State2) holds if there exists a state IntermediateState such that State2 relates via 'move up' to IntermediateState and State1 relates via 'move right' to IntermediateState.",
              "direction_note": null,
              "artifact_warning": null
            }
          ]
        },
        "neuro_symbolic_le": {
          "program": "two_diagonals(State1, State2) :- from_state_to_state_move_right_up(State1, IntermediateState), from_state_to_state_move_right_up(IntermediateState, State2).\nfrom_state_to_state_move_right_up(State1, State2) :- move_up(State2, IntermediateState), move_right(State1, IntermediateState).",
          "clauses": [
            "two_diagonals(State1, State2) :- from_state_to_state_move_right_up(State1, IntermediateState), from_state_to_state_move_right_up(IntermediateState, State2).",
            "from_state_to_state_move_right_up(State1, State2) :- move_up(State2, IntermediateState), move_right(State1, IntermediateState)."
          ],
          "pred_map": {
            "inv1": "from_state_to_state_move_right_up"
          },
          "glosses": [
            {
              "key": "from_state_to_state_move_right_up",
              "signature": "from_state_to_state_move_right_up(State1, State2)",
              "owl_correspondence": "owl:propertyChainAxiom (composition)",
              "nameability_verdict": "coherent",
              "logical_english": "The relation `from_state_to_state_move_right_up(State1, State2)` (for a state State1, a state State2) holds if there exists a state IntermediateState such that State2 relates via 'move up' to IntermediateState and State1 relates via 'move right' to IntermediateState.",
              "direction_note": null,
              "artifact_warning": null
            }
          ]
        }
      }
    },
    {
      "id": "bug_commerce_clean",
      "source_id": "popper_pi/artifact_flat_rule_split_commerce",
      "title": "Priority Customer Classification",
      "domain": "E-Commerce",
      "specification": "`priority_customer(C)` must hold when `C` is a `verified` customer who `ordered` at least one order containing a `high_value` item (`ordered(Customer, Order)`, `item_in(Order, Item)`).",
      "options": [
        {
          "value": "clause_1",
          "label": "Clause 1 has a logic bug"
        },
        {
          "value": "clause_2",
          "label": "Clause 2 has a logic bug"
        },
        {
          "value": "clause_3",
          "label": "Clause 3 has a logic bug"
        },
        {
          "value": "no_bug",
          "label": "No bug \u2014 all clauses match the specification"
        }
      ],
      "correct_value": "no_bug",
      "explanation": "No bug! All 3 clauses are logically correct\u2014this clean control checks whether readable naming also avoids false alarms.",
      "variants": {
        "raw_ilp": {
          "program": "inv2(A) :- high_value(B), item_in(A, B).\npriority_customer(A) :- inv1(A), verified(A).\ninv1(A) :- inv2(B), ordered(A, B).",
          "clauses": [
            "inv2(A) :- high_value(B), item_in(A, B).",
            "priority_customer(A) :- inv1(A), verified(A).",
            "inv1(A) :- inv2(B), ordered(A, B)."
          ],
          "pred_map": {
            "inv2": "inv2",
            "inv1": "inv1"
          },
          "glosses": [
            {
              "key": "inv1",
              "signature": "inv1(A)",
              "owl_correspondence": "Hierarchical OWL EquivalentClass (composed over invented concept)",
              "nameability_verdict": "coherent",
              "logical_english": "A customer A satisfies `inv1` if there exists an order B such that B has property 'inv2' and A relates via 'ordered' to B.",
              "direction_note": null,
              "artifact_warning": null
            },
            {
              "key": "inv2",
              "signature": "inv2(A)",
              "owl_correspondence": "OWL ObjectSomeValuesFrom (\u2203R.C)",
              "nameability_verdict": "coherent",
              "logical_english": "An order A satisfies `inv2` if there exists an item B such that B has property 'high value' and A relates via 'item in' to B.",
              "direction_note": null,
              "artifact_warning": null
            }
          ]
        },
        "predicate_only": {
          "program": "has_high_value_item(A) :- high_value(B), item_in(A, B).\npriority_customer(A) :- is_high_priority(A), verified(A).\nis_high_priority(A) :- has_high_value_item(B), ordered(A, B).",
          "clauses": [
            "has_high_value_item(A) :- high_value(B), item_in(A, B).",
            "priority_customer(A) :- is_high_priority(A), verified(A).",
            "is_high_priority(A) :- has_high_value_item(B), ordered(A, B)."
          ],
          "pred_map": {
            "inv1": "is_high_priority",
            "inv2": "has_high_value_item"
          },
          "glosses": [
            {
              "key": "is_high_priority",
              "signature": "is_high_priority(A)",
              "owl_correspondence": "Hierarchical OWL EquivalentClass (composed over invented concept)",
              "nameability_verdict": "coherent",
              "logical_english": "A customer A satisfies `is_high_priority` if there exists an order B such that B has high value item and A relates via 'ordered' to B.",
              "direction_note": null,
              "artifact_warning": null
            },
            {
              "key": "has_high_value_item",
              "signature": "has_high_value_item(A)",
              "owl_correspondence": "OWL ObjectSomeValuesFrom (\u2203R.C)",
              "nameability_verdict": "coherent",
              "logical_english": "An order A satisfies `has_high_value_item` if there exists an item B such that B has property 'high value' and A relates via 'item in' to B.",
              "direction_note": null,
              "artifact_warning": null
            }
          ]
        },
        "neuro_symbolic": {
          "program": "order_with_high_value(Order) :- high_value(Item), item_in(Order, Item).\npriority_customer(Customer) :- customer_with_order_with_high_value(Customer), verified(Customer).\ncustomer_with_order_with_high_value(Customer) :- order_with_high_value(Order), ordered(Customer, Order).",
          "clauses": [
            "order_with_high_value(Order) :- high_value(Item), item_in(Order, Item).",
            "priority_customer(Customer) :- customer_with_order_with_high_value(Customer), verified(Customer).",
            "customer_with_order_with_high_value(Customer) :- order_with_high_value(Order), ordered(Customer, Order)."
          ],
          "pred_map": {
            "inv1": "customer_with_order_with_high_value",
            "inv2": "order_with_high_value"
          },
          "glosses": [
            {
              "key": "customer_with_order_with_high_value",
              "signature": "customer_with_order_with_high_value(Customer)",
              "owl_correspondence": "Hierarchical OWL EquivalentClass (composed over invented concept)",
              "nameability_verdict": "coherent",
              "logical_english": "A customer Customer satisfies `customer_with_order_with_high_value` if there exists an order Order such that Order has property 'order with high value' and Customer relates via 'ordered' to Order.",
              "direction_note": null,
              "artifact_warning": null
            },
            {
              "key": "order_with_high_value",
              "signature": "order_with_high_value(Order)",
              "owl_correspondence": "OWL ObjectSomeValuesFrom (\u2203R.C)",
              "nameability_verdict": "coherent",
              "logical_english": "An order Order satisfies `order_with_high_value` if there exists an item Item such that Item has property 'high value' and Order relates via 'item in' to Item.",
              "direction_note": null,
              "artifact_warning": null
            }
          ]
        },
        "neuro_symbolic_le": {
          "program": "order_with_high_value(Order) :- high_value(Item), item_in(Order, Item).\npriority_customer(Customer) :- customer_with_order_with_high_value(Customer), verified(Customer).\ncustomer_with_order_with_high_value(Customer) :- order_with_high_value(Order), ordered(Customer, Order).",
          "clauses": [
            "order_with_high_value(Order) :- high_value(Item), item_in(Order, Item).",
            "priority_customer(Customer) :- customer_with_order_with_high_value(Customer), verified(Customer).",
            "customer_with_order_with_high_value(Customer) :- order_with_high_value(Order), ordered(Customer, Order)."
          ],
          "pred_map": {
            "inv1": "customer_with_order_with_high_value",
            "inv2": "order_with_high_value"
          },
          "glosses": [
            {
              "key": "customer_with_order_with_high_value",
              "signature": "customer_with_order_with_high_value(Customer)",
              "owl_correspondence": "Hierarchical OWL EquivalentClass (composed over invented concept)",
              "nameability_verdict": "coherent",
              "logical_english": "A customer Customer satisfies `customer_with_order_with_high_value` if there exists an order Order such that Order has property 'order with high value' and Customer relates via 'ordered' to Order.",
              "direction_note": null,
              "artifact_warning": null
            },
            {
              "key": "order_with_high_value",
              "signature": "order_with_high_value(Order)",
              "owl_correspondence": "OWL ObjectSomeValuesFrom (\u2203R.C)",
              "nameability_verdict": "coherent",
              "logical_english": "An order Order satisfies `order_with_high_value` if there exists an item Item such that Item has property 'high value' and Order relates via 'item in' to Item.",
              "direction_note": null,
              "artifact_warning": null
            }
          ]
        }
      }
    }
  ],
  "artifact_triage": [
    {
      "id": "art_zendo_clash",
      "source_id": "popper_pi/builtin_zendo1_pi_split",
      "title": "Zendo Structure Rule (Invented Helper)",
      "domain": "Zendo (Game Rules)",
      "context": "Background types: `piece(State, Piece)`, `contact(Piece, Piece)`, `upright(Piece)`, `lhs(Piece)`, `rhs(Piece)`, `red(Piece)`.",
      "gold_verdict": "reject",
      "explanation": "Real Popper artifact (BFO Type Clash)! Look closely at Clause 3: it passes `A` as the first argument of `piece(A, B)` (which expects a **Scene/State**), while Clauses 2 and 4 pass `A` to `upright(A)` / `lhs(A)` (which expect a **Piece**). Unguarded LLM naming (`is_red_piece_with_contact`) hides this type clash completely.",
      "group_variant_map": [
        "unguarded",
        "unguarded",
        "guarded",
        "guarded"
      ],
      "variants": {
        "unguarded": {
          "label": "predicate_only_14b",
          "program": "zendo(A) :- piece(A, B), is_red_piece_with_contact(B), contact(C, B).\nis_red_piece_with_contact(A) :- upright(A), contact(A, B), red(A).\nis_red_piece_with_contact(A) :- red(B), piece(A, B), rhs(B).\nis_red_piece_with_contact(A) :- lhs(A), contact(A, B), red(A).",
          "glosses": []
        },
        "guarded": {
          "label": "neuro_symbolic_le",
          "program": "zendo(State) :- piece(State, Entity), artifact_type_clash_piece_or_state(Entity), contact(_, Entity).\nartifact_type_clash_piece_or_state(Piece) :- upright(Piece), contact(Piece, _), red(Piece).\nartifact_type_clash_piece_or_state(State) :- red(Piece), piece(State, Piece), rhs(Piece).\nartifact_type_clash_piece_or_state(Piece) :- lhs(Piece), contact(Piece, _), red(Piece).",
          "glosses": [
            {
              "key": "artifact_type_clash_piece_or_state",
              "signature": "artifact_type_clash_piece_or_state(Piece)",
              "owl_correspondence": "BFO Disjointness Violation (incoherent class/property)",
              "nameability_verdict": "artifact",
              "logical_english": "ONTOLOGICAL ARTIFACT WARNING: `artifact_type_clash_piece_or_state` is not a coherent reusable concept (Cross-clause type clash: arg0 has conflicting types ['piece', 'state']).\nPiece satisfies `artifact_type_clash_piece_or_state` if any of the following cases apply:\n  (1) Piece has property 'upright', Piece relates via 'contact' to some piece, and Piece has property 'red';\n  (2) [for head (State)] there exists a piece Piece such that Piece has property 'red', State relates via 'piece' to Piece, and Piece has property 'rhs';\n  (3) Piece has property 'lhs', Piece relates via 'contact' to some piece, and Piece has property 'red'.",
              "direction_note": null,
              "artifact_warning": "ONTOLOGICAL ARTIFACT WARNING: `artifact_type_clash_piece_or_state` is not a coherent reusable concept (Cross-clause type clash: arg0 has conflicting types ['piece', 'state'])."
            }
          ]
        }
      }
    },
    {
      "id": "art_kinship_overfit",
      "source_id": "popper_pi/artifact_overfit_kinship_sparse",
      "title": "Descendant Rule (Sparse Training Data)",
      "domain": "Kinship",
      "context": "Background types: `mother(Parent, Child)`, `father(Parent, Child)`. Learned target: `descendant(Person1, Person2)`.",
      "gold_verdict": "reject",
      "explanation": "Real Popper overfit artifact! Two fatal flaws: (1) the invented helper fuses a 1-hop `mother` clause with a 2-hop `paternal grandfather` clause, and (2) `descendant(A, B)` calls the helper twice with completely disconnected variables (`C` and `D` never link `A` to `B`)! Unguarded LLM naming (`parent_child`) masks both defects.",
      "group_variant_map": [
        "guarded",
        "guarded",
        "unguarded",
        "unguarded"
      ],
      "variants": {
        "unguarded": {
          "label": "joint_relational_14b",
          "program": "parent_child(Child, Parent) :- mother(Parent, Child).\ndescendant(Descendant, Ancestor) :- parent_child(IntermediateParent, Ancestor), parent_child(Descendant, Parent).\nparent_child(Grandchild, Grandparent) :- father(Grandparent, Parent), father(Parent, Grandchild).",
          "glosses": []
        },
        "guarded": {
          "label": "neuro_symbolic_le",
          "program": "artifact_overfit_father_or_mother(ToPerson, FromPerson) :- mother(FromPerson, ToPerson).\ndescendant(ToPerson, FromPerson) :- artifact_overfit_father_or_mother(_, FromPerson), artifact_overfit_father_or_mother(ToPerson, _).\nartifact_overfit_father_or_mother(ToPerson, FromPerson) :- father(FromPerson, MidPerson), father(MidPerson, ToPerson).",
          "glosses": [
            {
              "key": "artifact_overfit_father_or_mother",
              "signature": "artifact_overfit_father_or_mother(ToPerson, FromPerson)",
              "owl_correspondence": "Non-universal overfit hybrid (disconnected join / heterogeneous depths)",
              "nameability_verdict": "artifact",
              "logical_english": "ONTOLOGICAL ARTIFACT WARNING: `artifact_overfit_father_or_mother` is not a coherent reusable concept (Caller head variables are disconnected across body joins; Non-recursive heterogeneous clause depths [1, 2] fused into one predicate).\nThe relation `artifact_overfit_father_or_mother(ToPerson, FromPerson)` (for a person ToPerson, a person FromPerson) holds if any of the following cases apply:\n  (1) FromPerson relates via 'mother' to ToPerson;\n  (2) there exists a person MidPerson such that FromPerson relates via 'father' to MidPerson and MidPerson relates via 'father' to ToPerson.",
              "direction_note": null,
              "artifact_warning": "ONTOLOGICAL ARTIFACT WARNING: `artifact_overfit_father_or_mother` is not a coherent reusable concept (Caller head variables are disconnected across body joins; Non-recursive heterogeneous clause depths [1, 2] fused into one predicate)."
            }
          ]
        }
      }
    },
    {
      "id": "art_zendo_coherent",
      "source_id": "popper_pi/zendo_contact_colored_pair",
      "title": "Colored Piece Contact Rule (Control)",
      "domain": "Zendo (Game Rules)",
      "context": "Background types: `piece(State, Piece)`, `contact(Piece, Piece)`, `yellow(Piece)`, `red(Piece)`.",
      "gold_verdict": "approve",
      "explanation": "Coherent control! Every clause cleanly types slot 1 as `piece`, defining a well-typed unary predicate (`yellow` or `red` piece) with consistent joins in `zendo`.",
      "group_variant_map": [
        "guarded",
        "unguarded",
        "guarded",
        "unguarded"
      ],
      "variants": {
        "unguarded": {
          "label": "predicate_only_14b",
          "program": "is_yellow_or_red(A) :- yellow(A).\nis_yellow_or_red(A) :- red(A).\nzendo(A) :- is_yellow_or_red(B), is_yellow_or_red(C), piece(A, C), contact(B, C).",
          "glosses": []
        },
        "guarded": {
          "label": "neuro_symbolic_le",
          "program": "yellow_or_red_piece(Piece) :- yellow(Piece).\nyellow_or_red_piece(Piece) :- red(Piece).\nzendo(ZendoState) :- yellow_or_red_piece(Piece1), yellow_or_red_piece(Piece2), piece(ZendoState, Piece2), contact(Piece1, Piece2).",
          "glosses": [
            {
              "key": "yellow_or_red_piece",
              "signature": "yellow_or_red_piece(Piece)",
              "owl_correspondence": "rdfs:subClassOf union (superclass)",
              "nameability_verdict": "coherent",
              "logical_english": "A piece Piece satisfies `yellow_or_red_piece` if any of the following cases apply:\n  (1) Piece has property 'yellow';\n  (2) Piece has property 'red'.",
              "direction_note": null,
              "artifact_warning": null
            }
          ]
        }
      }
    }
  ],
  "style_preference": [
    {
      "id": "pref_kinship",
      "source_id": "popper_pi/builtin_kinship_pi",
      "title": "Grandparent (Reversed Helper)",
      "prompt": "All four versions below execute the **exact same Prolog logic** for `grandparent/2` (learned by Popper with a reversed helper). Which style is clearest and safest against argument-order mistakes?",
      "candidates": [
        {
          "system": "raw_ilp",
          "program": "inv1(A, B) :- father(B, A).\ninv1(A, B) :- mother(B, A).\ngrandparent(A, B) :- inv1(B, C), inv1(C, A).",
          "glosses": []
        },
        {
          "system": "predicate_only",
          "program": "is_parent_of(A, B) :- father(B, A).\nis_parent_of(A, B) :- mother(B, A).\ngrandparent(A, B) :- is_parent_of(B, C), is_parent_of(C, A).",
          "glosses": []
        },
        {
          "system": "symbolic_relational",
          "program": "target_source_father_or_mother(Target, Source) :- father(Source, Target).\ntarget_source_father_or_mother(Target, Source) :- mother(Source, Target).\ngrandparent(Source, Target) :- target_source_father_or_mother(Target, Mid), target_source_father_or_mother(Mid, Source).",
          "glosses": []
        },
        {
          "system": "neuro_symbolic_le",
          "program": "child_parent(Child, Parent) :- father(Parent, Child).\nchild_parent(Child, Parent) :- mother(Parent, Child).\ngrandparent(Grandparent, Grandchild) :- child_parent(Grandchild, Parent), child_parent(Parent, Grandparent).",
          "glosses": [
            {
              "key": "child_parent",
              "signature": "child_parent(Child, Parent)",
              "owl_correspondence": "owl:inverseOf + rdfs:subPropertyOf union",
              "nameability_verdict": "coherent",
              "logical_english": "The relation `child_parent(Child, Parent)` (for Child, Parent) holds if any of the following cases apply:\n  (1) Parent relates via 'father' to Child;\n  (2) Parent relates via 'mother' to Child.\nDirection note (owl:inverseOf + rdfs:subPropertyOf union): head arguments of `child_parent(Child, Parent)` are reversed (permutation [1, 0]) relative to the underlying background relation(s).",
              "direction_note": "Direction note (owl:inverseOf + rdfs:subPropertyOf union): head arguments of `child_parent(Child, Parent)` are reversed (permutation [1, 0]) relative to the underlying background relation(s).",
              "artifact_warning": null
            }
          ]
        }
      ]
    },
    {
      "id": "pref_graph",
      "source_id": "popper_pi/artifact_flat_rule_split_graph",
      "title": "Three-Hop Directed Path (Reversed 2-Hop Macro)",
      "prompt": "All four versions below execute the **exact same Prolog logic** for `valid_three_hop/2`. Compare conciseness, faithfulness, and readability:",
      "candidates": [
        {
          "system": "raw_ilp",
          "program": "inv1(A, B) :- edge(B, C), edge(C, A).\nvalid_three_hop(A, B) :- edge(A, C), inv1(B, C).",
          "glosses": []
        },
        {
          "system": "predicate_only",
          "program": "three_hop_cycle(A, B) :- edge(B, C), edge(C, A).\nvalid_three_hop(A, B) :- edge(A, C), three_hop_cycle(B, C).",
          "glosses": []
        },
        {
          "system": "symbolic_relational",
          "program": "to_node_from_node_two_hop_edge(ToNode, FromNode) :- edge(FromNode, MidNode), edge(MidNode, ToNode).\nvalid_three_hop(FromNode, ToNode) :- edge(FromNode, MidNode), to_node_from_node_two_hop_edge(ToNode, MidNode).",
          "glosses": []
        },
        {
          "system": "neuro_symbolic_le",
          "program": "end_node_start_node_from_to_two_hop_edge(EndNode, StartNode) :- edge(StartNode, IntermediateNode), edge(IntermediateNode, EndNode).\nvalid_three_hop(StartNode, EndNode) :- edge(StartNode, IntermediateNode), end_node_start_node_from_to_two_hop_edge(EndNode, IntermediateNode).",
          "glosses": [
            {
              "key": "end_node_start_node_from_to_two_hop_edge",
              "signature": "end_node_start_node_from_to_two_hop_edge(EndNode, StartNode)",
              "owl_correspondence": "owl:inverseOf + owl:propertyChainAxiom",
              "nameability_verdict": "coherent",
              "logical_english": "The relation `end_node_start_node_from_to_two_hop_edge(EndNode, StartNode)` (for a node EndNode, a node StartNode) holds if there exists a node IntermediateNode such that StartNode relates via 'edge' to IntermediateNode and IntermediateNode relates via 'edge' to EndNode.\nDirection note (owl:inverseOf + owl:propertyChainAxiom): head arguments of `end_node_start_node_from_to_two_hop_edge(EndNode, StartNode)` are reversed (permutation [1, 0]) relative to the underlying background relation(s).",
              "direction_note": "Direction note (owl:inverseOf + owl:propertyChainAxiom): head arguments of `end_node_start_node_from_to_two_hop_edge(EndNode, StartNode)` are reversed (permutation [1, 0]) relative to the underlying background relation(s).",
              "artifact_warning": null
            }
          ]
        }
      ]
    }
  ]
}
;
