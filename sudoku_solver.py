from copy import deepcopy


class Box:
    def __init__(self, x: int, y: int, *, initial_value: int = 0):
        self.x = x
        self.y = y
        self.possible_values = set(range(1, 10))

        # An `initial_value` of 0 means unset
        if initial_value != 0:
            self.value = initial_value

    def remove_possibility(self, *value: int):
        for val in value:
            self.possible_values.discard(val)

    @property
    def value(self) -> int | None:
        if len(self.possible_values) != 1:
            return None

        return next(iter(self.possible_values))

    @value.setter
    def value(self, val: int):
        self.possible_values = {val}

    @property
    def is_solved(self) -> bool:
        return self.value is not None

    @property
    def is_valid(self) -> bool:
        return len(self.possible_values) > 0


class ConstraintUnit:
    def __init__(self):
        self.boxes = []

    def add_box(self, box: Box):
        self.boxes.append(box)

    def resolve(self):
        solved_values = set()
        for box in self.boxes:
            if box.is_solved:
                solved_values.add(box.value)

        for box in self.boxes:
            if box.is_solved:
                continue

            box.remove_possibility(*solved_values)

            # Exit early on the first invalid box
            if not box.is_valid:
                return

    @property
    def is_valid(self) -> bool:
        solved_values = []
        for box in self.boxes:
            if not box.is_valid:
                return False

            if box.is_solved:
                solved_values.append(box.value)

        return len(solved_values) == len(set(solved_values))


class SudokuGrid:
    def __init__(self, initial_values: list[list[int]] | None = None):
        self.horizontal_constraints = [ConstraintUnit() for _ in range(9)]
        self.vertical_constraints = [ConstraintUnit() for _ in range(9)]
        self.box_constraints = [ConstraintUnit() for _ in range(9)]

        if initial_values is None:
            self.box_grid = [[Box(x, y) for x in range(9)] for y in range(9)]
        else:
            self.box_grid = [
                [Box(x, y, initial_value=initial_values[y][x]) for x in range(9)]
                for y in range(9)
            ]

        for box_row in self.box_grid:
            for box in box_row:
                horizontal_constr_id = box.y
                vertical_constr_id = box.x
                box_constr_id = (box.x // 3) + 3 * (box.y // 3)

                self.horizontal_constraints[horizontal_constr_id].add_box(box)
                self.vertical_constraints[vertical_constr_id].add_box(box)
                self.box_constraints[box_constr_id].add_box(box)

    def add_init_box(self, x: int, y: int, *, value: int):
        box = self.box_grid[y][x]
        box.value = value

    def solve_by_zug_zwang(self):
        def _zug_zwang_helper(sudoku: SudokuGrid) -> list[SudokuGrid]:
            for y in range(len(sudoku.box_grid)):
                box_row = sudoku.box_grid[y]
                for x in range(len(box_row)):
                    box = box_row[x]
                    if box.is_solved:
                        continue

                    sudoku_bkp = deepcopy(sudoku)
                    ret = []
                    for possible_value in box.possible_values:
                        should_recurse = True
                        inner_box = sudoku.box_grid[y][x]
                        inner_box.value = possible_value

                        for constr in (
                            sudoku.horizontal_constraints
                            + sudoku.vertical_constraints
                            + sudoku.box_constraints
                        ):
                            constr.resolve()

                        # Check sudoku validity
                        for constr in (
                            sudoku.horizontal_constraints
                            + sudoku.vertical_constraints
                            + sudoku.box_constraints
                        ):
                            if not constr.is_valid:
                                sudoku = deepcopy(sudoku_bkp)
                                should_recurse = False
                                break

                        if should_recurse:
                            ret += _zug_zwang_helper(sudoku)

                            # Reset the `sudoku` for the future `possible_value`
                            sudoku = deepcopy(sudoku_bkp)

                    return ret

            return [sudoku]

        results = _zug_zwang_helper(deepcopy(self))

        print(f"Found {len(results)} solution{'s' if len(results) != 1 else ''}!")

        for solution in results:
            # Write the values from `solution` to `self` and `print`.
            # The final `solution` will remain in `self` as one valid solution
            for y in range(len(self.box_grid)):
                box_row = self.box_grid[y]
                solution_row = solution.box_grid[y]

                for x in range(len(box_row)):
                    box = box_row[x]
                    solution_box = solution_row[x]

                    box.value = solution_box.value

            self.print()

    def print(self):
        for y in range(9):
            if y % 3 == 0:
                print("-" * 13)

            for x in range(9):
                if x % 3 == 0:
                    print("|", end="")

                box = self.box_grid[y][x]
                if box.value is not None:
                    print(box.value, end="")
                else:
                    print(" ", end="")

            print("|")
        print("-" * 13)


def main1():
    sudoku = SudokuGrid(
        [
            [0, 0, 0, 9, 0, 0, 2, 6, 0],
            [0, 2, 0, 5, 4, 0, 3, 0, 0],
            [9, 0, 0, 0, 7, 0, 0, 0, 0],
            [0, 9, 8, 0, 0, 0, 1, 0, 0],
            [6, 0, 0, 7, 0, 3, 0, 0, 5],
            [0, 0, 2, 0, 0, 0, 7, 9, 0],
            [0, 0, 0, 0, 3, 0, 0, 0, 2],
            [0, 0, 5, 0, 8, 9, 0, 1, 0],
            [0, 6, 1, 0, 0, 7, 0, 0, 0],
        ]
    )

    sudoku.print()
    sudoku.solve_by_zug_zwang()


def main2():
    sudoku = SudokuGrid(
        [
            [9, 0, 6, 0, 5, 0, 8, 0, 0],
            [0, 3, 0, 0, 0, 0, 0, 0, 0],
            [7, 5, 0, 0, 0, 0, 0, 0, 0],
            [1, 6, 0, 0, 0, 4, 0, 0, 2],
            [0, 9, 0, 7, 0, 2, 0, 1, 0],
            [3, 0, 0, 1, 0, 0, 0, 5, 6],
            [0, 0, 0, 0, 0, 0, 0, 2, 7],
            [0, 0, 0, 0, 0, 0, 0, 8, 0],
            [0, 0, 3, 0, 8, 0, 6, 0, 9],
        ]
    )

    sudoku.print()
    sudoku.solve_by_zug_zwang()


def main3():
    sudoku = SudokuGrid(
        [
            [2, 0, 0, 3, 0, 0, 0, 0, 0],
            [8, 0, 0, 7, 0, 9, 0, 0, 5],
            [3, 0, 4, 0, 0, 0, 0, 0, 9],
            [0, 0, 9, 6, 2, 0, 0, 0, 0],
            [0, 0, 3, 4, 0, 1, 9, 0, 0],
            [0, 0, 0, 0, 9, 5, 6, 0, 0],
            [6, 0, 0, 0, 0, 0, 1, 0, 4],
            [9, 0, 0, 2, 0, 4, 0, 0, 7],
            [0, 0, 0, 0, 0, 7, 0, 0, 6],
        ]
    )

    sudoku.print()
    sudoku.solve_by_zug_zwang()


if __name__ == "__main__":
    main1()

    main2()

    main3()
