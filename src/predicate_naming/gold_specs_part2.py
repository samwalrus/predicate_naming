"""Curated gold Prolog programs with helper predicates (Part 2: Strings, Numbers, Games/Spatial, Structural Objects, Knowledge Graphs)."""

from __future__ import annotations

from typing import Any

GOLD_SPECS_PART2: list[dict[str, Any]] = [
    # -------------------------------------------------------------------------
    # DOMAIN 5: STRINGS & SEQUENCES (6 programs)
    # -------------------------------------------------------------------------
    {
        "id": "str_01_valid_code_token",
        "domain": "strings",
        "description": "Code token where first two chars are alphanumeric_upper (upper or digit).",
        "target_pred": "valid_code/1",
        "helpers": [
            {
                "name": "upper_or_digit",
                "arity": 1,
                "relational_name": "upper_or_digit_char",
                "lexical_name": "upper_or_digit",
                "arg_types": ["char"],
                "is_asymmetric_binary": False,
            }
        ],
        "gold_program": """
upper_or_digit(Char) :- upper(Char).
upper_or_digit(Char) :- digit(Char).
valid_code(Token) :- first_char(Token, First), second_char(Token, Second), upper_or_digit(First), upper_or_digit(Second).
""",
        "bk": """
first_char(t1, c_A). second_char(t1, c_1).
first_char(t2, c_B). second_char(t2, c_C).
first_char(t3, c_a). second_char(t3, c_1).
first_char(t4, c_A). second_char(t4, c_b).
upper(c_A). upper(c_B). upper(c_C).
digit(c_1). digit(c_2).
lower(c_a). lower(c_b).
""",
        "bias": """
head_pred(valid_code,1).
body_pred(first_char,2).
body_pred(second_char,2).
body_pred(upper,1).
body_pred(digit,1).
body_pred(lower,1).
type(valid_code,(token,)).
type(first_char,(token,char)).
type(second_char,(token,char)).
type(upper,(char,)).
type(digit,(char,)).
type(lower,(char,)).
""",
        "pos_exs": ["valid_code(t1)", "valid_code(t2)"],
        "neg_exs": ["valid_code(t3)", "valid_code(t4)"],
    },
    {
        "id": "str_02_dna_complement",
        "domain": "strings",
        "description": "DNA reverse-complement check via base_complement(Base1, Base2) helper.",
        "target_pred": "complementary_strands/2",
        "helpers": [
            {
                "name": "base_complement",
                "arity": 2,
                "relational_name": "base_complement_pair",
                "lexical_name": "complement",
                "arg_types": ["base", "base"],
                "is_asymmetric_binary": False,
            }
        ],
        "gold_program": """
base_complement(Base1, Base2) :- watson_crick(Base1, Base2).
base_complement(Base1, Base2) :- watson_crick(Base2, Base1).
complementary_strands([], []).
complementary_strands([Base1|Rest1], [Base2|Rest2]) :- base_complement(Base1, Base2), complementary_strands(Rest1, Rest2).
""",
        "bk": """
watson_crick(a, t).
watson_crick(c, g).
""",
        "bias": """
head_pred(complementary_strands,2).
body_pred(watson_crick,2).
type(complementary_strands,(strand,strand)).
type(watson_crick,(base,base)).
""",
        "pos_exs": ["complementary_strands([a,c,g,t], [t,g,c,a])", "complementary_strands([t,t], [a,a])"],
        "neg_exs": ["complementary_strands([a,c], [a,c])", "complementary_strands([a,g], [t,a])"],
    },
    {
        "id": "str_03_vowel_cluster",
        "domain": "strings",
        "description": "Word contains two adjacent vowels via is_vowel(Letter) helper.",
        "target_pred": "has_vowel_pair/1",
        "helpers": [
            {
                "name": "is_vowel",
                "arity": 1,
                "relational_name": "vowel_char",
                "lexical_name": "is_vowel",
                "arg_types": ["char"],
                "is_asymmetric_binary": False,
            }
        ],
        "gold_program": """
is_vowel(Char) :- front_vowel(Char).
is_vowel(Char) :- back_vowel(Char).
has_vowel_pair([Char1, Char2|_]) :- is_vowel(Char1), is_vowel(Char2).
has_vowel_pair([_|Rest]) :- has_vowel_pair(Rest).
""",
        "bk": """
front_vowel(e). front_vowel(i).
back_vowel(a). back_vowel(o). back_vowel(u).
""",
        "bias": """
head_pred(has_vowel_pair,1).
body_pred(front_vowel,1).
body_pred(back_vowel,1).
type(has_vowel_pair,(word,)).
type(front_vowel,(char,)).
type(back_vowel,(char,)).
""",
        "pos_exs": ["has_vowel_pair([r,a,i,n])", "has_vowel_pair([b,o,a,t])"],
        "neg_exs": ["has_vowel_pair([c,a,t])", "has_vowel_pair([d,o,g])", "has_vowel_pair([a])"],
    },
    {
        "id": "str_04_identifier_start",
        "domain": "strings",
        "description": "Valid identifier token using ident_char(Char) helper.",
        "target_pred": "valid_ident/1",
        "helpers": [
            {
                "name": "ident_char",
                "arity": 1,
                "relational_name": "identifier_char",
                "lexical_name": "ident_char",
                "arg_types": ["char"],
                "is_asymmetric_binary": False,
            }
        ],
        "gold_program": """
ident_char(Char) :- letter(Char).
ident_char(Char) :- digit(Char).
ident_char(Char) :- underscore(Char).
valid_ident([First|Rest]) :- letter(First), all_ident_chars(Rest).
all_ident_chars([]).
all_ident_chars([Char|Chars]) :- ident_char(Char), all_ident_chars(Chars).
""",
        "bk": """
letter(a). letter(b). letter(x).
digit(0). digit(1).
underscore(u_score).
""",
        "bias": """
head_pred(valid_ident,1).
body_pred(letter,1).
body_pred(digit,1).
body_pred(underscore,1).
type(valid_ident,(chars,)).
type(letter,(char,)).
type(digit,(char,)).
type(underscore,(char,)).
""",
        "pos_exs": ["valid_ident([a, 1, u_score, b])", "valid_ident([x])"],
        "neg_exs": ["valid_ident([1, a])", "valid_ident([u_score, a])", "valid_ident([])"],
    },
    {
        "id": "str_05_prefix_match",
        "domain": "strings",
        "description": "List starts with prefix via list_append(Prefix, Suffix, Full) helper.",
        "target_pred": "has_prefix/2",
        "helpers": [
            {
                "name": "list_append",
                "arity": 3,
                "relational_name": "prefix_suffix_combined",
                "lexical_name": "append",
                "arg_types": ["list", "list", "list"],
                "is_asymmetric_binary": False,
            }
        ],
        "gold_program": """
list_append([], Suffix, Suffix).
list_append([Elem|Prefix], Suffix, [Elem|Combined]) :- list_append(Prefix, Suffix, Combined).
has_prefix(Prefix, FullList) :- list_append(Prefix, _, FullList).
""",
        "bk": "",
        "bias": """
head_pred(has_prefix,2).
type(has_prefix,(list,list)).
""",
        "pos_exs": ["has_prefix([a,b], [a,b,c,d])", "has_prefix([], [a,b])"],
        "neg_exs": ["has_prefix([b,c], [a,b,c])", "has_prefix([a,b,c], [a,b])"],
    },
    {
        "id": "str_06_bracket_pair",
        "domain": "strings",
        "description": "Adjacent matching bracket pair via matching_brackets(Open, Close) helper.",
        "target_pred": "has_empty_pair/1",
        "helpers": [
            {
                "name": "matching_brackets",
                "arity": 2,
                "relational_name": "open_close_bracket",
                "lexical_name": "matches_bracket",
                "arg_types": ["symbol", "symbol"],
                "is_asymmetric_binary": True,
            }
        ],
        "gold_program": """
matching_brackets(Open, Close) :- paren_pair(Open, Close).
matching_brackets(Open, Close) :- brace_pair(Open, Close).
has_empty_pair([Open, Close|_]) :- matching_brackets(Open, Close).
has_empty_pair([_|Rest]) :- has_empty_pair(Rest).
""",
        "bk": """
paren_pair(lparen, rparen).
brace_pair(lbrace, rbrace).
""",
        "bias": """
head_pred(has_empty_pair,1).
body_pred(paren_pair,2).
body_pred(brace_pair,2).
type(has_empty_pair,(tokens,)).
type(paren_pair,(symbol,symbol)).
type(brace_pair,(symbol,symbol)).
""",
        "pos_exs": ["has_empty_pair([lparen, rparen])", "has_empty_pair([x, lbrace, rbrace, y])"],
        "neg_exs": ["has_empty_pair([lparen, rbrace])", "has_empty_pair([rparen, lparen])"],
    },
    # -------------------------------------------------------------------------
    # DOMAIN 6: NUMBERS & ARITHMETIC RELATIONS (6 programs)
    # -------------------------------------------------------------------------
    {
        "id": "num_01_pythagorean",
        "domain": "numbers",
        "description": "Pythagorean triple check via int_square(Num, Square) helper.",
        "target_pred": "pythagorean_triple/3",
        "helpers": [
            {
                "name": "int_square",
                "arity": 2,
                "relational_name": "number_square",
                "lexical_name": "square",
                "arg_types": ["int", "int"],
                "is_asymmetric_binary": True,
            }
        ],
        "gold_program": """
int_square(Num, Square) :- Square is Num * Num.
pythagorean_triple(SideA, SideB, Hypotenuse) :- SideA > 0, SideB > 0, Hypotenuse > 0, int_square(SideA, SqA), int_square(SideB, SqB), int_square(Hypotenuse, SqC), SqC =:= SqA + SqB.
""",
        "bk": "",
        "bias": """
head_pred(pythagorean_triple,3).
type(pythagorean_triple,(int,int,int)).
""",
        "pos_exs": ["pythagorean_triple(3, 4, 5)", "pythagorean_triple(5, 12, 13)"],
        "neg_exs": ["pythagorean_triple(2, 3, 4)", "pythagorean_triple(5, 4, 3)"],
    },
    {
        "id": "num_02_divisible_chain",
        "domain": "numbers",
        "description": "Three-number divisibility chain via divides(Divisor, Dividend) helper.",
        "target_pred": "divisible_chain/3",
        "helpers": [
            {
                "name": "divides",
                "arity": 2,
                "relational_name": "divisor_dividend",
                "lexical_name": "divides",
                "arg_types": ["int", "int"],
                "is_asymmetric_binary": True,
            }
        ],
        "gold_program": """
divides(Divisor, Dividend) :- Divisor > 0, Rem is Dividend mod Divisor, Rem =:= 0.
divisible_chain(Small, Mid, Large) :- divides(Small, Mid), divides(Mid, Large).
""",
        "bk": "",
        "bias": """
head_pred(divisible_chain,3).
type(divisible_chain,(int,int,int)).
""",
        "pos_exs": ["divisible_chain(2, 6, 18)", "divisible_chain(3, 9, 27)"],
        "neg_exs": ["divisible_chain(18, 6, 2)", "divisible_chain(2, 5, 10)"],
    },
    {
        "id": "num_03_interval_overlap",
        "domain": "numbers",
        "description": "Interval overlap check via point_in_interval(Point, Low, High) helper.",
        "target_pred": "intervals_overlap/4",
        "helpers": [
            {
                "name": "in_interval",
                "arity": 3,
                "relational_name": "point_low_high",
                "lexical_name": "in_interval",
                "arg_types": ["int", "int", "int"],
                "is_asymmetric_binary": False,
            }
        ],
        "gold_program": """
in_interval(Point, Low, High) :- Point >= Low, Point =< High.
intervals_overlap(Low1, High1, Low2, High2) :- in_interval(Low1, Low2, High2).
intervals_overlap(Low1, High1, Low2, High2) :- in_interval(Low2, Low1, High1).
""",
        "bk": "",
        "bias": """
head_pred(intervals_overlap,4).
type(intervals_overlap,(int,int,int,int)).
""",
        "pos_exs": ["intervals_overlap(1, 5, 3, 8)", "intervals_overlap(4, 9, 1, 5)", "intervals_overlap(2, 6, 3, 4)"],
        "neg_exs": ["intervals_overlap(1, 3, 4, 7)", "intervals_overlap(8, 10, 1, 5)"],
    },
    {
        "id": "num_04_same_parity",
        "domain": "numbers",
        "description": "Two integers share parity via is_even(Num) helper.",
        "target_pred": "same_parity/2",
        "helpers": [
            {
                "name": "is_even",
                "arity": 1,
                "relational_name": "even_int",
                "lexical_name": "is_even",
                "arg_types": ["int"],
                "is_asymmetric_binary": False,
            }
        ],
        "gold_program": """
is_even(Num) :- Rem is Num mod 2, Rem =:= 0.
same_parity(Num1, Num2) :- is_even(Num1), is_even(Num2).
same_parity(Num1, Num2) :- \\+ is_even(Num1), \\+ is_even(Num2).
""",
        "bk": "",
        "bias": """
head_pred(same_parity,2).
type(same_parity,(int,int)).
""",
        "pos_exs": ["same_parity(2, 8)", "same_parity(3, 9)", "same_parity(0, 4)"],
        "neg_exs": ["same_parity(2, 3)", "same_parity(7, 4)"],
    },
    {
        "id": "num_05_coprime_pair",
        "domain": "numbers",
        "description": "Coprime integers via Euclidean int_gcd(Num1, Num2, Gcd) helper.",
        "target_pred": "coprime/2",
        "helpers": [
            {
                "name": "int_gcd",
                "arity": 3,
                "relational_name": "num1_num2_gcd",
                "lexical_name": "gcd",
                "arg_types": ["int", "int", "int"],
                "is_asymmetric_binary": False,
            }
        ],
        "gold_program": """
int_gcd(Num, 0, Num) :- Num > 0.
int_gcd(Num1, Num2, Gcd) :- Num2 > 0, Rem is Num1 mod Num2, int_gcd(Num2, Rem, Gcd).
coprime(Num1, Num2) :- int_gcd(Num1, Num2, 1).
""",
        "bk": "",
        "bias": """
head_pred(coprime,2).
type(coprime,(int,int)).
""",
        "pos_exs": ["coprime(8, 15)", "coprime(7, 13)"],
        "neg_exs": ["coprime(6, 9)", "coprime(12, 18)"],
    },
    {
        "id": "num_06_factorial_ratio",
        "domain": "numbers",
        "description": "Factorial check via fact_acc(N, Acc, Result) tail-recursive helper.",
        "target_pred": "factorial/2",
        "helpers": [
            {
                "name": "fact_acc",
                "arity": 3,
                "relational_name": "n_acc_factorial",
                "lexical_name": "fact_acc",
                "arg_types": ["int", "int", "int"],
                "is_asymmetric_binary": False,
            }
        ],
        "gold_program": """
fact_acc(0, Result, Result).
fact_acc(Num, Acc, Result) :- Num > 0, NextAcc is Acc * Num, PrevNum is Num - 1, fact_acc(PrevNum, NextAcc, Result).
factorial(Num, Result) :- fact_acc(Num, 1, Result).
""",
        "bk": "",
        "bias": """
head_pred(factorial,2).
type(factorial,(int,int)).
direction(factorial,(in,out)).
""",
        "pos_exs": ["factorial(5, 120)", "factorial(0, 1)", "factorial(4, 24)"],
        "neg_exs": ["factorial(5, 24)", "factorial(3, 9)"],
    },
    # -------------------------------------------------------------------------
    # DOMAIN 7: GAMES, GRIDWORLD & SPATIAL (7 programs)
    # -------------------------------------------------------------------------
    {
        "id": "game_01_robot_double_diag",
        "domain": "games",
        "description": "Robot two diagonal steps via step_diagonal(Start, Next) macro helper.",
        "target_pred": "two_diagonals/2",
        "helpers": [
            {
                "name": "step_diagonal",
                "arity": 2,
                "relational_name": "state_diagonal_state",
                "lexical_name": "step_diagonal",
                "arg_types": ["state", "state"],
                "is_asymmetric_binary": True,
            }
        ],
        "gold_program": """
step_diagonal(Start, End) :- move_right(Start, Mid), move_up(Mid, End).
two_diagonals(Origin, Dest) :- step_diagonal(Origin, Midpoint), step_diagonal(Midpoint, Dest).
""",
        "bk": """
move_right(s00, s10). move_up(s10, s11).
move_right(s11, s21). move_up(s21, s22).
move_right(s01, s11). move_up(s11, s12).
move_right(s12, s22). move_up(s22, s23).
""",
        "bias": """
head_pred(two_diagonals,2).
body_pred(move_right,2).
body_pred(move_up,2).
type(two_diagonals,(state,state)).
type(move_right,(state,state)).
type(move_up,(state,state)).
""",
        "pos_exs": ["two_diagonals(s00, s22)", "two_diagonals(s01, s23)"],
        "neg_exs": ["two_diagonals(s00, s11)", "two_diagonals(s22, s00)", "two_diagonals(s00, s23)"],
    },
    {
        "id": "game_02_queen_two_steps",
        "domain": "games",
        "description": "Chess queen two-step reach via queen_step(FromSquare, ToSquare) helper.",
        "target_pred": "two_queen_steps/2",
        "helpers": [
            {
                "name": "queen_step",
                "arity": 2,
                "relational_name": "from_square_to_square",
                "lexical_name": "queen_step",
                "arg_types": ["square", "square"],
                "is_asymmetric_binary": True,
            }
        ],
        "gold_program": """
queen_step(FromSq, ToSq) :- rook_step(FromSq, ToSq).
queen_step(FromSq, ToSq) :- bishop_step(FromSq, ToSq).
two_queen_steps(StartSq, EndSq) :- queen_step(StartSq, MidSq), queen_step(MidSq, EndSq).
""",
        "bk": """
rook_step(a1, a2). rook_step(a2, a3). bishop_step(a1, b2). bishop_step(b2, c3).
bishop_step(a2, b3). rook_step(b2, c2).
""",
        "bias": """
head_pred(two_queen_steps,2).
body_pred(rook_step,2).
body_pred(bishop_step,2).
type(two_queen_steps,(square,square)).
type(rook_step,(square,square)).
type(bishop_step,(square,square)).
""",
        "pos_exs": ["two_queen_steps(a1, a3)", "two_queen_steps(a1, c3)", "two_queen_steps(a1, b3)", "two_queen_steps(a1, c2)"],
        "neg_exs": ["two_queen_steps(a1, a2)", "two_queen_steps(c3, a1)", "two_queen_steps(a3, a1)"],
    },
    {
        "id": "game_03_safe_knight_jump",
        "domain": "games",
        "description": "Safe knight jump between squares satisfying safe_square(Square) helper.",
        "target_pred": "safe_jump/2",
        "helpers": [
            {
                "name": "safe_square",
                "arity": 1,
                "relational_name": "safe_square",
                "lexical_name": "is_safe",
                "arg_types": ["square"],
                "is_asymmetric_binary": False,
            }
        ],
        "gold_program": """
safe_square(Square) :- protected(Square).
safe_square(Square) :- fortified(Square).
safe_jump(FromSq, ToSq) :- knight_jump(FromSq, ToSq), safe_square(FromSq), safe_square(ToSq).
""",
        "bk": """
knight_jump(a1, b3). knight_jump(b3, c1). knight_jump(c1, a2).
protected(a1). fortified(b3). protected(c1).
""",
        "bias": """
head_pred(safe_jump,2).
body_pred(knight_jump,2).
body_pred(protected,1).
body_pred(fortified,1).
type(safe_jump,(square,square)).
type(knight_jump,(square,square)).
type(protected,(square,)).
type(fortified,(square,)).
""",
        "pos_exs": ["safe_jump(a1, b3)", "safe_jump(b3, c1)"],
        "neg_exs": ["safe_jump(c1, a2)", "safe_jump(b3, a1)"],
    },
    {
        "id": "game_04_horizontal_steps",
        "domain": "games",
        "description": "Two horizontal steps via horizontal_step(State, NextState) helper.",
        "target_pred": "two_horizontal/2",
        "helpers": [
            {
                "name": "horizontal_step",
                "arity": 2,
                "relational_name": "state_horizontal_next",
                "lexical_name": "horizontal_step",
                "arg_types": ["state", "state"],
                "is_asymmetric_binary": False,
            }
        ],
        "gold_program": """
horizontal_step(State, NextState) :- move_left(State, NextState).
horizontal_step(State, NextState) :- move_right(State, NextState).
two_horizontal(Start, End) :- horizontal_step(Start, Mid), horizontal_step(Mid, End).
""",
        "bk": """
move_right(s00, s10). move_right(s10, s20).
move_left(s20, s10). move_left(s10, s00).
move_up(s00, s01).
""",
        "bias": """
head_pred(two_horizontal,2).
body_pred(move_left,2).
body_pred(move_right,2).
body_pred(move_up,2).
type(two_horizontal,(state,state)).
type(move_left,(state,state)).
type(move_right,(state,state)).
type(move_up,(state,state)).
""",
        "pos_exs": ["two_horizontal(s00, s20)", "two_horizontal(s20, s00)", "two_horizontal(s00, s00)"],
        "neg_exs": ["two_horizontal(s00, s10)", "two_horizontal(s00, s01)"],
    },
    {
        "id": "game_05_maze_passable",
        "domain": "games",
        "description": "Passable maze corridor using passable_cell(Cell) helper avoiding traps/walls.",
        "target_pred": "safe_two_step_maze/2",
        "helpers": [
            {
                "name": "passable_step",
                "arity": 2,
                "relational_name": "from_cell_to_open_cell",
                "lexical_name": "passable_step",
                "arg_types": ["cell", "cell"],
                "is_asymmetric_binary": True,
            }
        ],
        "gold_program": """
passable_step(FromCell, ToCell) :- adj(FromCell, ToCell), \\+ wall(ToCell), \\+ trap(ToCell).
safe_two_step_maze(StartCell, EndCell) :- passable_step(StartCell, MidCell), passable_step(MidCell, EndCell).
""",
        "bk": """
adj(c1, c2). adj(c2, c3). adj(c1, c4). adj(c4, c5). adj(c2, c6).
wall(c4). trap(c6).
""",
        "bias": """
head_pred(safe_two_step_maze,2).
body_pred(adj,2).
body_pred(wall,1).
body_pred(trap,1).
type(safe_two_step_maze,(cell,cell)).
type(adj,(cell,cell)).
type(wall,(cell,)).
type(trap,(cell,)).
""",
        "pos_exs": ["safe_two_step_maze(c1, c3)"],
        "neg_exs": ["safe_two_step_maze(c1, c5)", "safe_two_step_maze(c1, c6)", "safe_two_step_maze(c3, c1)"],
    },
    {
        "id": "game_06_zendo_warm_contact",
        "domain": "zendo",
        "description": "Zendo structure with touching warm-colored pieces via warm_color(Piece) helper.",
        "target_pred": "zendo_warm_pair/1",
        "helpers": [
            {
                "name": "warm_piece",
                "arity": 1,
                "relational_name": "warm_colored_piece",
                "lexical_name": "warm_piece",
                "arg_types": ["piece"],
                "is_asymmetric_binary": False,
            }
        ],
        "gold_program": """
warm_piece(Piece) :- red(Piece).
warm_piece(Piece) :- yellow(Piece).
zendo_warm_pair(State) :- piece(State, Piece1), piece(State, Piece2), contact(Piece1, Piece2), warm_piece(Piece1), warm_piece(Piece2).
""",
        "bk": """
piece(s1, p1). piece(s1, p2). contact(p1, p2). red(p1). yellow(p2).
piece(s2, p3). piece(s2, p4). contact(p3, p4). red(p3). blue(p4).
piece(s3, p5). piece(s3, p6). red(p5). yellow(p6).
""",
        "bias": """
head_pred(zendo_warm_pair,1).
body_pred(piece,2).
body_pred(contact,2).
body_pred(red,1).
body_pred(yellow,1).
body_pred(blue,1).
type(zendo_warm_pair,(state,)).
type(piece,(state,piece)).
type(contact,(piece,piece)).
type(red,(piece,)).
type(yellow,(piece,)).
type(blue,(piece,)).
""",
        "pos_exs": ["zendo_warm_pair(s1)"],
        "neg_exs": ["zendo_warm_pair(s2)", "zendo_warm_pair(s3)"],
    },
    {
        "id": "game_07_card_face_pair",
        "domain": "games",
        "description": "Hand contains two distinct royal cards via royal_card(Card) helper.",
        "target_pred": "has_royal_pair/1",
        "helpers": [
            {
                "name": "royal_card",
                "arity": 1,
                "relational_name": "royal_card",
                "lexical_name": "is_royal",
                "arg_types": ["card"],
                "is_asymmetric_binary": False,
            }
        ],
        "gold_program": """
royal_card(Card) :- king(Card).
royal_card(Card) :- queen(Card).
royal_card(Card) :- jack(Card).
has_royal_pair(Hand) :- in_hand(Hand, Card1), in_hand(Hand, Card2), Card1 \\= Card2, royal_card(Card1), royal_card(Card2).
""",
        "bk": """
in_hand(h1, k_spades). in_hand(h1, q_hearts).
in_hand(h2, k_clubs). in_hand(h2, n7_diamonds).
in_hand(h3, j_spades). in_hand(h3, q_clubs).
king(k_spades). king(k_clubs). queen(q_hearts). queen(q_clubs). jack(j_spades).
""",
        "bias": """
head_pred(has_royal_pair,1).
body_pred(in_hand,2).
body_pred(king,1).
body_pred(queen,1).
body_pred(jack,1).
type(has_royal_pair,(hand,)).
type(in_hand,(hand,card)).
type(king,(card,)).
type(queen,(card,)).
type(jack,(card,)).
""",
        "pos_exs": ["has_royal_pair(h1)", "has_royal_pair(h3)"],
        "neg_exs": ["has_royal_pair(h2)"],
    },
    # -------------------------------------------------------------------------
    # DOMAIN 8: TRAINS, BIOMEDICAL & KNOWLEDGE GRAPHS (7 programs)
    # -------------------------------------------------------------------------
    {
        "id": "trains_01_coupled_short_closed",
        "domain": "trains",
        "description": "Eastbound train with two coupled short closed cars via compact_closed_car(Car) helper.",
        "target_pred": "eastbound/1",
        "helpers": [
            {
                "name": "short_closed_car",
                "arity": 1,
                "relational_name": "short_closed_car",
                "lexical_name": "short_closed_car",
                "arg_types": ["car"],
                "is_asymmetric_binary": False,
            }
        ],
        "gold_program": """
short_closed_car(Car) :- short(Car), roof_closed(Car).
eastbound(Train) :- has_car(Train, Car1), has_car(Train, Car2), coupled(Car1, Car2), short_closed_car(Car1), short_closed_car(Car2).
""",
        "bk": """
has_car(t1, c1). has_car(t1, c2). coupled(c1, c2). short(c1). roof_closed(c1). short(c2). roof_closed(c2).
has_car(t2, c3). has_car(t2, c4). coupled(c3, c4). short(c3). roof_closed(c3). long(c4). roof_closed(c4).
""",
        "bias": """
head_pred(eastbound,1).
body_pred(has_car,2).
body_pred(coupled,2).
body_pred(short,1).
body_pred(long,1).
body_pred(roof_closed,1).
type(eastbound,(train,)).
type(has_car,(train,car)).
type(coupled,(car,car)).
type(short,(car,)).
type(long,(car,)).
type(roof_closed,(car,)).
""",
        "pos_exs": ["eastbound(t1)"],
        "neg_exs": ["eastbound(t2)"],
    },
    {
        "id": "trains_02_curved_load_car",
        "domain": "trains",
        "description": "Train carrying curved load via car_with_round_load(Car) helper.",
        "target_pred": "has_two_round_cars/1",
        "helpers": [
            {
                "name": "car_with_round_load",
                "arity": 1,
                "relational_name": "round_load_car",
                "lexical_name": "car_with_round_load",
                "arg_types": ["car"],
                "is_asymmetric_binary": False,
            }
        ],
        "gold_program": """
car_with_round_load(Car) :- has_load(Car, Load), circle(Load).
car_with_round_load(Car) :- has_load(Car, Load), oval(Load).
has_two_round_cars(Train) :- has_car(Train, Car1), has_car(Train, Car2), Car1 \\= Car2, car_with_round_load(Car1), car_with_round_load(Car2).
""",
        "bk": """
has_car(t1, c1). has_car(t1, c2). has_load(c1, l1). circle(l1). has_load(c2, l2). oval(l2).
has_car(t2, c3). has_car(t2, c4). has_load(c3, l3). circle(l3). has_load(c4, l4). rectangle(l4).
""",
        "bias": """
head_pred(has_two_round_cars,1).
body_pred(has_car,2).
body_pred(has_load,2).
body_pred(circle,1).
body_pred(oval,1).
body_pred(rectangle,1).
type(has_two_round_cars,(train,)).
type(has_car,(train,car)).
type(has_load,(car,load)).
type(circle,(load,)).
type(oval,(load,)).
type(rectangle,(load,)).
""",
        "pos_exs": ["has_two_round_cars(t1)"],
        "neg_exs": ["has_two_round_cars(t2)"],
    },
    {
        "id": "bio_01_gene_cascade",
        "domain": "biomedical",
        "description": "Two-step gene regulatory cascade via regulates(Regulator, Target) helper.",
        "target_pred": "indirectly_regulates/2",
        "helpers": [
            {
                "name": "regulates",
                "arity": 2,
                "relational_name": "regulator_target_gene",
                "lexical_name": "regulates",
                "arg_types": ["gene", "gene"],
                "is_asymmetric_binary": True,
            }
        ],
        "gold_program": """
regulates(Regulator, Target) :- activates(Regulator, Target).
regulates(Regulator, Target) :- inhibits(Regulator, Target).
indirectly_regulates(Upstream, Downstream) :- regulates(Upstream, Mediator), regulates(Mediator, Downstream).
""",
        "bk": """
activates(g1, g2). inhibits(g2, g3).
inhibits(g4, g5). activates(g5, g6).
""",
        "bias": """
head_pred(indirectly_regulates,2).
body_pred(activates,2).
body_pred(inhibits,2).
type(indirectly_regulates,(gene,gene)).
type(activates,(gene,gene)).
type(inhibits,(gene,gene)).
""",
        "pos_exs": ["indirectly_regulates(g1, g3)", "indirectly_regulates(g4, g6)"],
        "neg_exs": ["indirectly_regulates(g3, g1)", "indirectly_regulates(g1, g2)", "indirectly_regulates(g1, g6)"],
    },
    {
        "id": "bio_02_drug_contraindication",
        "domain": "biomedical",
        "description": "Drug-patient contraindication via affects_organ(Drug, Organ) helper.",
        "target_pred": "contraindicated/2",
        "helpers": [
            {
                "name": "stresses_organ",
                "arity": 2,
                "relational_name": "drug_stressed_organ",
                "lexical_name": "stresses_organ",
                "arg_types": ["drug", "organ"],
                "is_asymmetric_binary": True,
            }
        ],
        "gold_program": """
stresses_organ(Drug, Organ) :- metabolized_by(Drug, Organ), hepatotoxic(Drug).
stresses_organ(Drug, Organ) :- cleared_by(Drug, Organ), nephrotoxic(Drug).
contraindicated(Drug, Patient) :- stresses_organ(Drug, Organ), impaired_organ(Patient, Organ).
""",
        "bk": """
metabolized_by(drug_a, liver). hepatotoxic(drug_a).
cleared_by(drug_b, kidney). nephrotoxic(drug_b).
metabolized_by(drug_c, liver).
impaired_organ(pat1, liver). impaired_organ(pat2, kidney).
""",
        "bias": """
head_pred(contraindicated,2).
body_pred(metabolized_by,2).
body_pred(cleared_by,2).
body_pred(hepatotoxic,1).
body_pred(nephrotoxic,1).
body_pred(impaired_organ,2).
type(contraindicated,(drug,patient)).
type(metabolized_by,(drug,organ)).
type(cleared_by,(drug,organ)).
type(hepatotoxic,(drug,)).
type(nephrotoxic,(drug,)).
type(impaired_organ,(patient,organ)).
""",
        "pos_exs": ["contraindicated(drug_a, pat1)", "contraindicated(drug_b, pat2)"],
        "neg_exs": ["contraindicated(drug_a, pat2)", "contraindicated(drug_c, pat1)", "contraindicated(drug_b, pat1)"],
    },
    {
        "id": "bio_03_shared_pathway",
        "domain": "biomedical",
        "description": "Two drugs target the same biological pathway via drug_pathway(Drug, Pathway) helper.",
        "target_pred": "shared_pathway_drugs/2",
        "helpers": [
            {
                "name": "drug_pathway",
                "arity": 2,
                "relational_name": "drug_target_pathway",
                "lexical_name": "targets_pathway",
                "arg_types": ["drug", "pathway"],
                "is_asymmetric_binary": True,
            }
        ],
        "gold_program": """
drug_pathway(Drug, Pathway) :- binds_protein(Drug, Protein), in_pathway(Protein, Pathway).
shared_pathway_drugs(Drug1, Drug2) :- drug_pathway(Drug1, Pathway), drug_pathway(Drug2, Pathway), Drug1 \\= Drug2.
""",
        "bk": """
binds_protein(d1, p1). binds_protein(d2, p2). binds_protein(d3, p3).
in_pathway(p1, mapk). in_pathway(p2, mapk). in_pathway(p3, wnt).
""",
        "bias": """
head_pred(shared_pathway_drugs,2).
body_pred(binds_protein,2).
body_pred(in_pathway,2).
type(shared_pathway_drugs,(drug,drug)).
type(binds_protein,(drug,protein)).
type(in_pathway,(protein,pathway)).
""",
        "pos_exs": ["shared_pathway_drugs(d1, d2)", "shared_pathway_drugs(d2, d1)"],
        "neg_exs": ["shared_pathway_drugs(d1, d3)", "shared_pathway_drugs(d1, d1)"],
    },
    {
        "id": "kg_01_same_studio_cast",
        "domain": "knowledge_graph",
        "description": "Two actors worked for the same director via worked_with_director(Actor, Director) helper.",
        "target_pred": "shared_director/2",
        "helpers": [
            {
                "name": "actor_director",
                "arity": 2,
                "relational_name": "actor_director",
                "lexical_name": "worked_for_director",
                "arg_types": ["person", "person"],
                "is_asymmetric_binary": True,
            }
        ],
        "gold_program": """
actor_director(Actor, Director) :- acted_in(Actor, Movie), directed(Director, Movie).
shared_director(Actor1, Actor2) :- actor_director(Actor1, Director), actor_director(Actor2, Director), Actor1 \\= Actor2.
""",
        "bk": """
acted_in(a1, m1). acted_in(a2, m2). acted_in(a3, m3).
directed(d1, m1). directed(d1, m2). directed(d2, m3).
""",
        "bias": """
head_pred(shared_director,2).
body_pred(acted_in,2).
body_pred(directed,2).
type(shared_director,(person,person)).
type(acted_in,(person,movie)).
type(directed,(person,movie)).
""",
        "pos_exs": ["shared_director(a1, a2)", "shared_director(a2, a1)"],
        "neg_exs": ["shared_director(a1, a3)", "shared_director(a1, a1)"],
    },
    {
        "id": "kg_02_vuln_exposure",
        "domain": "knowledge_graph",
        "description": "Service exposed to critical CVE via service_uses_lib(Service, Library) helper.",
        "target_pred": "vulnerable_service/1",
        "helpers": [
            {
                "name": "uses_library",
                "arity": 2,
                "relational_name": "service_library",
                "lexical_name": "uses_library",
                "arg_types": ["service", "library"],
                "is_asymmetric_binary": True,
            }
        ],
        "gold_program": """
uses_library(Service, Library) :- direct_import(Service, Library).
uses_library(Service, Library) :- direct_import(Service, MidLib), lib_depends(MidLib, Library).
vulnerable_service(Service) :- uses_library(Service, Library), has_cve(Library, Cve), critical(Cve).
""",
        "bk": """
direct_import(auth_svc, jwt_lib). lib_depends(jwt_lib, crypto_lib).
direct_import(img_svc, png_lib).
has_cve(crypto_lib, cve_1). critical(cve_1).
has_cve(png_lib, cve_2). low_severity(cve_2).
""",
        "bias": """
head_pred(vulnerable_service,1).
body_pred(direct_import,2).
body_pred(lib_depends,2).
body_pred(has_cve,2).
body_pred(critical,1).
type(vulnerable_service,(service,)).
type(direct_import,(service,library)).
type(lib_depends,(library,library)).
type(has_cve,(library,cve)).
type(critical,(cve,)).
""",
        "pos_exs": ["vulnerable_service(auth_svc)"],
        "neg_exs": ["vulnerable_service(img_svc)"],
    },
]
