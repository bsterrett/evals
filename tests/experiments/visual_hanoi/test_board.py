from collections import deque
from itertools import permutations
import unittest

from visual_hanoi.board import distance, legal_moves, optimal_moves, stacks


def reference_graph(n):
    """Breadth-first search from the goal, moving disks on physical stacks."""
    goal = ((), (), tuple(range(n, 0, -1)))
    queue = deque([goal])
    depths = {goal: 0}
    graph = {}

    def encode(board):
        pegs = [""] * n
        for peg, stack in zip("ABC", board):
            for disk in stack:
                pegs[disk - 1] = peg
        return "".join(pegs)

    while queue:
        board = queue.popleft()
        moves = {}
        for i, j in permutations(range(3), 2):
            if not board[i] or (board[j] and board[i][-1] > board[j][-1]):
                continue
            after = list(board)
            after[i], after[j] = board[i][:-1], board[j] + board[i][-1:]
            neighbor = tuple(after)
            moves[f"MOVE {'ABC'[i]} {'ABC'[j]}"] = encode(neighbor)
            if neighbor not in depths:
                depths[neighbor] = depths[board] + 1
                queue.append(neighbor)
        graph[encode(board)] = (depths[board], moves)
    return graph


class BoardTests(unittest.TestCase):
    def test_against_independent_search_for_every_position(self):
        for n in range(1, 8):
            graph = reference_graph(n)
            self.assertEqual(len(graph), 3**n)
            for state, (depth, moves) in graph.items():
                self.assertEqual(distance(state), depth, state)
                self.assertEqual(legal_moves(state), moves, state)
                expected = tuple(m for m, after in moves.items() if graph[after][0] == depth - 1)
                self.assertEqual(optimal_moves(state), expected, state)

    def test_research_note_examples(self):
        for state, a, b, c, count, first in (
            ("ABCAB", [4, 1], [5, 2], [3], 21, "MOVE A B"),
            ("ABCBA", [5, 1], [4, 2], [3], 23, "MOVE A C"),
            ("CAACA", [5, 3, 2], [], [4, 1], 25, "MOVE C A"),
            ("CACAA", [5, 4, 2], [], [3, 1], 27, "MOVE C B"),
        ):
            self.assertEqual(stacks(state), {"A": a, "B": b, "C": c})
            self.assertEqual(distance(state), count)
            self.assertEqual(optimal_moves(state), (first,))

    def test_invalid_state(self):
        for state in ("", "A" * 8, "ABD", "a", "C ", "B\n", None, ["A"]):
            for operation in (distance, legal_moves, optimal_moves, stacks):
                with self.subTest(state=state, operation=operation.__name__):
                    with self.assertRaises(ValueError):
                        operation(state)
