pos(valid_prefix([a, 1, b])).
pos(valid_prefix([e, o, c])).
pos(valid_prefix([2, 3, d])).
pos(valid_prefix([4, u, k])).
pos(valid_prefix([i, 0])).
neg(valid_prefix([b, a, c])).
neg(valid_prefix([a, b, c])).
neg(valid_prefix([1, k, o])).
neg(valid_prefix([d, 2, e])).
neg(valid_prefix([c, m, 3])).
neg(valid_prefix([k, e, 1])).
neg(valid_prefix([a])).
neg(valid_prefix([])).
