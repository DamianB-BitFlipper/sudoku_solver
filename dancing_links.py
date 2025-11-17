from __future__ import annotations

from typing import Iterator

import itertools


class ColumnHeader:
    def __init__(self):
        self.head_elem = None
        self.n_elems = 0
        self.elements = []

    def set_id(self, i: int):
        self.i = i

    def add_elem2d(self, elem: Elem2D):
        # If this is the first `elem`, mark it also as the `head_elem`
        if not self.elements:
            self.head_elem = elem

        self.n_elems += 1
        self.elements.append(elem)


class Box:
    def __init__(self, x: int, y: int, value: int):
        self.x = x
        self.y = y
        self.value = value

        self.head_elem = None
        self.elements = []

    def add_elem2d(self, elem: Elem2D):
        # If this is the first `elem`, mark it also as the `head_elem`
        if not self.elements:
            self.head_elem = elem

        self.elements.append(elem)


class Elem2D:
    def __init__(self, column: ColumnHeader, box: Box):
        # Initialize to a fully self-referential element
        self.up = self
        self.down = self
        self.left = self
        self.right = self

        # Store the data payload and mark ourselves
        self.box = box
        self.box.add_elem2d(self)

        # Record the `column` and mark ourselves
        self.column = column
        self.column.add_elem2d(self)

    def horizontal_iter(self) -> Iterator[Elem2D]:
        start = self
        cur = start
        yield cur

        cur = cur.right
        while cur is not start:
            yield cur
            cur = cur.right

    def vertical_iter(self) -> Iterator[Elem2D]:
        start = self
        cur = start
        yield cur

        cur = cur.down
        while cur is not start:
            yield cur
            cur = cur.down

    def unlink(self):
        # Check to see if we should move the head elements of the `self.box` and `self.column`
        if self.box.head_elem is self:
            # If we are the last element of this circular list
            if self.right is self:
                self.box.head_elem = None
            else:
                self.box.head_elem = self.right

        if self.column.head_elem is self:
            # If we are the last element of this circular list
            if self.down is self:
                self.column.head_elem = None
            else:
                self.column.head_elem = self.down

        # Decrement the column element counter
        self.column.n_elems -= 1

        # Remove ourselves from the 2D list structure
        self.up.down = self.down
        self.down.up = self.up

        self.left.right = self.right
        self.right.left = self.left

    def relink(self):
        # If the `self.box` or `self.column` have no head elements, mark ourselves
        if self.box.head_elem is None:
            self.box.head_elem = self

        if self.column.head_elem is None:
            self.column.head_elem = self

        # Increment the column element counter
        self.column.n_elems += 1

        # Re-add ourselves to the 2D list structure
        self.up.down = self
        self.down.up = self

        self.left.right = self
        self.right.left = self


class SudokuGrid:
    def __init__(self, initial_values: list[list[int]]):
        self.solution_steps = []
        self.backtracking_stack = []

        # There are 324 constraints
        # - 81 constraints for each square can be occupied only once
        # - 9 * 9 constraints that there can be a number X in a column
        # - 9 * 9 constraints that there can be a number X in a row
        # - 9 * 9 constraints that there can be a number X in a square
        self.columns = {ColumnHeader() for _ in range(4 * 81)}

        # Populate the 729 possibilities
        # - 9 * 9 squares where each square can have 1-9 values
        self.boxes = {}
        for x in range(9):
            for y in range(9):
                for value in range(1, 10):
                    box = Box(x, y, value)
                    self.boxes[(x, y, value)] = box

        col_iter = iter(self.columns)

        # First populate all of the `Elem2D` for the constraint that each box in
        # the sudoku can be occupied only once. Consume the first 81 columns
        for i, occupied_once_col in enumerate(itertools.islice(col_iter, 81)):
            occupied_once_col.set_id(i)

            # For box (x, y) all values form exclusive candidates
            x = i % 9
            y = i // 9

            for value in range(1, 10):
                Elem2D(occupied_once_col, self.boxes[(x, y, value)])

        # Then populate all of the `Elem2D` for the constraint that each
        # column can only have distinct values. Consume the next 81 columns
        for i, vertical_constr_col in enumerate(itertools.islice(col_iter, 81)):
            vertical_constr_col.set_id(i + 81)

            # For box on column `x` with `value`, all `y`'s form exclusive candidates
            value = (i % 9) + 1  # `value` is 1 indexed
            x = i // 9

            for y in range(9):
                Elem2D(vertical_constr_col, self.boxes[(x, y, value)])

        # Then populate all of the `Elem2D` for the constraint that each
        # row can only have distinct values. Consume the next 81 columns
        for i, horizontal_constr_col in enumerate(itertools.islice(col_iter, 81)):
            horizontal_constr_col.set_id(i + 2 * 81)

            # For box on row `y` with `value`, all `x`'s form exclusive candidates
            value = (i % 9) + 1  # `value` is 1 indexed
            y = i // 9

            for x in range(9):
                Elem2D(horizontal_constr_col, self.boxes[(x, y, value)])

        # Then populate all of the `Elem2D` for the constraint that each
        # square can only have distinct values. Consume the next 81 columns
        for i, square_constr_col in enumerate(itertools.islice(col_iter, 81)):
            square_constr_col.set_id(i + 3 * 81)

            # For box in `square_id` with `value`, all `x` and `y`'s in
            # the square form exclusive candidates
            value = (i % 9) + 1  # `value` is 1 indexed
            square_id = i // 9

            square_top_left_x = 3 * (square_id % 3)
            square_top_left_y = 3 * (square_id // 3)

            for x_diff in range(3):
                for y_diff in range(3):
                    Elem2D(
                        square_constr_col,
                        self.boxes[
                            (
                                square_top_left_x + x_diff,
                                square_top_left_y + y_diff,
                                value,
                            )
                        ],
                    )

        # Now link all elements in each column vertically and circularly
        for col in self.columns:
            n_elems = len(col.elements)
            for i in range(n_elems):
                above_elem = col.elements[i - 1]
                cur_elem = col.elements[i]
                below_elem = col.elements[(i + 1) % n_elems]

                cur_elem.up = above_elem
                cur_elem.down = below_elem

        # Now link all elements for each box representing
        # the solution space horizontally and circularly
        for box in self.boxes.values():
            n_elems = len(box.elements)
            for i in range(n_elems):
                left_elem = box.elements[i - 1]
                cur_elem = box.elements[i]
                right_elem = box.elements[(i + 1) % n_elems]

                cur_elem.left = left_elem
                cur_elem.right = right_elem

        # Mark the `initial_values` as solution steps
        for y, initial_row in enumerate(initial_values):
            for x, value in enumerate(initial_row):
                # A `value` of 0 means blank space
                if value == 0:
                    continue

                self.add_solution_step(self.boxes[(x, y, value)])

    def add_solution_step(self, candidate_box: Box):
        self.solution_steps.append(candidate_box)

        # First, get all columns of that this `box` satisfies. These
        # represent the column constraints satisfied by the `box`
        assert candidate_box.head_elem is not None

        satisfied_columns = []
        for elem in candidate_box.head_elem.horizontal_iter():
            satisfied_columns.append(elem.column)

        # Sanity check the invariant that all elements in a row have different columns
        assert len(satisfied_columns) == len(set(satisfied_columns))

        # Then remove all elements in all of these columns, marking
        # them in the `self.backtracking_stack` in order of removal
        elements_to_remove = set()
        for column in satisfied_columns:
            assert column.head_elem is not None

            # For all rows in this column
            for col_elem in column.head_elem.vertical_iter():
                # Mark all elements in this row for removal
                for row_elem in col_elem.horizontal_iter():
                    elements_to_remove.add(row_elem)

            # Remove this satisfied `column` from the `self.columns`
            self.columns.remove(column)

        # Convert `elements_to_remove` to a list for stable ordering
        elements_to_remove_ls = list(elements_to_remove)

        # Remove all of the elements
        for elem in elements_to_remove_ls:
            elem.unlink()

        # Record all of the elements to remove as one unit in the `self.backtracking_stack`
        # But reversed to reflect the most recently removed is first
        self.backtracking_stack.append(elements_to_remove_ls[::-1])

    def pop_solution_step(self):
        self.solution_steps.pop()

        # Relink the elements in order of most recent unlinking
        elements_to_add = self.backtracking_stack.pop()
        for elem in elements_to_add:
            elem.relink()
            self.columns.add(elem.column)

    def solve(self) -> bool:
        # Seed the stack with the first column to try
        candidate_column_stack = [min(self.columns, key=lambda c: c.n_elems)]
        tried_elems = set()
        while candidate_column_stack:
            candidate_column = candidate_column_stack[-1]

            # An invalid `candidate_column` would never be put on the stack
            # since it is wrapped by an `is_valid` check
            assert candidate_column.head_elem

            local_tried_elems = set()
            for candidate_elem in candidate_column.head_elem.vertical_iter():
                local_tried_elems.add(candidate_elem)

                # Skip this `candidate_elem` if we tried it already in a previous search attempt
                if candidate_elem in tried_elems:
                    continue

                tried_elems.add(candidate_elem)

                self.add_solution_step(candidate_elem.box)

                # A solution was found, return it!
                if self.is_solved:
                    return True

                # Try the next column if this is a valid step
                if self.is_valid:
                    candidate_column_stack.append(
                        min(self.columns, key=lambda c: c.n_elems)
                    )
                    break

                # If this brings the sudoku board to an invalid state, undo this step
                # excluding the `candidate_elem`
                self.pop_solution_step()
            else:
                # All elements of the `candidate_column` were invalid
                # since the `break` was never hit, backtrack one level up
                tried_elems -= local_tried_elems
                candidate_column_stack.pop()
                self.pop_solution_step()

        # No solution found after exhausting the `candidate_column_stack`
        return False

    def print(self):
        for y in range(9):
            if y % 3 == 0:
                print("-" * 13)

            for x in range(9):
                if x % 3 == 0:
                    print("|", end="")

                box = [box for box in self.solution_steps if box.x == x and box.y == y]
                if box:
                    print(box[0].value, end="")
                else:
                    print(" ", end="")

            print("|")
        print("-" * 13)

    @property
    def is_valid(self) -> bool:
        return all(c.n_elems > 0 for c in self.columns)

    @property
    def is_solved(self) -> bool:
        return not self.columns


def main():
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
    solved = sudoku.solve()
    if not solved:
        raise ValueError("This sudoku has no solution!")

    sudoku.print()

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
    solved = sudoku.solve()
    if not solved:
        raise ValueError("This sudoku has no solution!")

    sudoku.print()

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
    solved = sudoku.solve()
    if not solved:
        raise ValueError("This sudoku has no solution!")

    sudoku.print()


if __name__ == "__main__":
    main()
