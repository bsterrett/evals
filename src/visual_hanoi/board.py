"""Three-peg Hanoi. Each character locates one disk, smallest first."""

PEGS = "ABC"


def _validate(state: str) -> None:
    if not isinstance(state, str) or not 1 <= len(state) <= 7 or any(p not in PEGS for p in state):
        raise ValueError("Expected 1 to 7 disk locations, each A, B or C")


def stacks(state: str) -> dict[str, list[int]]:
    """List each peg's disks from bottom to top, with 1 the smallest."""
    _validate(state)
    result = {peg: [] for peg in PEGS}
    for disk in range(len(state), 0, -1):
        result[state[disk - 1]].append(disk)
    return result


def distance(state: str) -> int:
    """Minimum legal moves from this position to a complete tower on C."""
    _validate(state)
    goal = "C"
    moves = 0
    for i in range(len(state) - 1, -1, -1):
        source = state[i]
        if source != goal:
            # First gather the i smaller disks on the spare peg (the next
            # subproblem). Moving this disk and then its stack costs 1 + (2**i - 1).
            moves += 2**i
            goal = next(p for p in PEGS if p != source and p != goal)
    return moves


def legal_moves(state: str) -> dict[str, str]:
    """Map each legal MOVE command to the position after that transfer."""
    _validate(state)
    tops = {peg: state.find(peg) for peg in PEGS}
    moves = {}
    for source, disk in tops.items():
        if disk == -1:
            continue
        for target, other in tops.items():
            if other == -1 or disk < other:
                moves[f"MOVE {source} {target}"] = state[:disk] + target + state[disk + 1:]
    return moves


def optimal_moves(state: str) -> tuple[str, ...]:
    """All legal first moves on a shortest path to C, empty at the goal."""
    remaining = distance(state) - 1
    return tuple(move for move, after in legal_moves(state).items() if distance(after) == remaining)
