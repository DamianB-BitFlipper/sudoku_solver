# Sudoku Solver

A Python implementation of a Sudoku solver using constraint-based solving with backtracking (zugzwang method).

## Requirements

- Python 3.6+

## Usage

Run the solver:

```bash
python sudoku_solver.py
```

The program includes two example Sudoku puzzles that will be solved and displayed.

## Algorithm

The solver uses a constraint propagation approach combined with backtracking to find solutions. It maintains possible values for each cell and eliminates impossibilities through row, column, and 3x3 box constraints.