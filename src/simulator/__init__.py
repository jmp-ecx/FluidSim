from __future__ import annotations
import random

from simulator.math import *

__all__ = [
    'Grid',
    'SOLID_CELL', 'LEFT_ALWAYS'
]

SOLID_CELL  = 0b0000_0001
LEFT_ALWAYS = 0b0000_0010

class Grid:
    FLUID_DENSITY = 1.0

    def __init__(self, width: int, height: int, cell_size: int, timestep: float) -> None:
        self.width = width
        self.height = height
        self.cell_size = cell_size
        self.timestep = timestep

        self.v_x = [[random.uniform(-1, 1) for _ in range(width + 1)] for _ in range(height)]
        self.v_y = [[random.uniform(-1, 1) for _ in range(width)] for _ in range(height + 1)]
        self.pressure = [[0.0 for _ in range(width)] for _ in range(height)]
        self.cell_props = [[0 for _ in range(width)] for _ in range(height)]

        for x in range(width):
            self.cell_props[0][x]          |= SOLID_CELL
            self.cell_props[height - 1][x] |= SOLID_CELL
        for y in range(height):
            self.cell_props[y][0]         |= SOLID_CELL | LEFT_ALWAYS
            self.cell_props[y][1]         |= LEFT_ALWAYS
            self.cell_props[y][width - 2] |= LEFT_ALWAYS
            self.cell_props[y][width - 1] |= SOLID_CELL | LEFT_ALWAYS

        for j in range(height-18):
            for i in range(3):
                self.cell_props[j+10][i+10] |= SOLID_CELL

        for j in range(height+1):
            for i in range(width):
                self.v_y[j][i] = 0.0
        for j in range(height):
            for i in range(width+1):
                self.v_x[j][i] = 0.0

    def is_type(self, x: int, y: int, typ: int) -> int:
        """  Checks if the cell at (x, y) is of the type provided.

        :param x: X-coord of the cell
        :param y: Y-coord of the cell
        :param typ: The type of cell to check if we are.
        :return:
        """
        return bool(self.cell_props[clampi(0, y, self.height - 1)][clampi(0, x, self.width - 1)] & typ)

    def velocity_at_grid_pt(self, x: int, y: int) -> tuple[float,float]:
        # Find the x velocity at point P by averaging the edges
        # Do the same for the y velocity
        # The resulting vector is the velocity at the center of the cell.
        # +--V--+
        # |     |
        # >  P  >
        # |     |
        # +--^--+

        x_vel_avg = (self.v_x[y][x] + self.v_x[y][x+1]) / 2.0
        y_vel_avg = (self.v_y[y][x] + self.v_y[y+1][x]) / 2.0
        return x_vel_avg, y_vel_avg

    def divergence(self, x: int, y: int) -> float:
        vt = self.v_y[y+0][x]
        vb = self.v_y[y+1][x]
        vl = self.v_x[y][x+0]
        vr = self.v_x[y][x+1]

        dx = (vr - vl) / float(self.cell_size)
        dy = (vt - vb) / float(self.cell_size)

        return dy + dx

    def divergence_bounds(self) -> tuple[float, float]:
        mx = 0.0
        mi = 0.0
        for j in range(self.height):
            for i in range(self.width):
                p = self.divergence(i, j)
                if p < mi: mi = p
                elif p > mx: mx = p
        return mx, mi

    def get_pressure(self, x: int, y: int) -> float:
        out_of_bounds = not ((0 < x < self.width-1) and (0 < y < self.height-1))
        return 0.0 if out_of_bounds else self.pressure[y][x]

    def solve_cell_pressure(self, x: int, y: int) -> None:
        ft = 0.0 if self.is_type(x, y-1, SOLID_CELL) else 1.0
        fb = 0.0 if self.is_type(x, y+1, SOLID_CELL) else 1.0
        fl = 0.0 if self.is_type(x-1, y, SOLID_CELL) else 1.0
        fr = 0.0 if self.is_type(x+1, y, SOLID_CELL) else 1.0
        fl = 1.0 if (fl or self.is_type(x-1, y, LEFT_ALWAYS)) else 0.0
        fr = 1.0 if (fr or self.is_type(x+1, y, LEFT_ALWAYS)) else 0.0

        # TODO - figure out how to work with FLOW_LEFT

        flow_edges = ft + fb + fl + fr

        if self.is_type(x, y, SOLID_CELL) or flow_edges == 0.0:
            self.pressure[y][x] = 0.0
            return

        pt = self.get_pressure(x+0, y-1) * ft
        pb = self.get_pressure(x+0, y+1) * fb
        pl = self.get_pressure(x-1, y+0) * fl
        pr = self.get_pressure(x+1, y+0) * fr

        vt = self.v_y[y+0][x] * ft
        vb = self.v_y[y+1][x] * fb
        vl = self.v_x[y][x+0] * fl
        vr = self.v_x[y][x+1] * fr

        p = pt + pb + pl + pr
        v = vt - vb + vr - vl
        self.pressure[y][x] = (p - Grid.FLUID_DENSITY * self.cell_size * v / self.timestep) / flow_edges

    def solve_pressure(self) -> None:
        for _ in range(10):
            for y in range(self.height):
                for x in range(self.width):
                    self.solve_cell_pressure(x, y)

    def pressure_bounds(self) -> tuple[float, float]:
        mx = 0.0
        mi = 0.0
        for j in range(self.height):
            for i in range(self.width):
                p = self.get_pressure(i, j)
                if p < mi: mi = p
                elif p > mx: mx = p
        return mx, mi

    def solve_velocity(self) -> None:
        k = self.timestep / (Grid.FLUID_DENSITY * self.cell_size)
        for y in range(len(self.v_x)):
            for x in range(len(self.v_x[y])):
                if (self.is_type(x,   y, LEFT_ALWAYS)
                 or self.is_type(x-1, y, LEFT_ALWAYS)):
                    self.v_x[y][x] = 1.0
                    continue

                if (self.is_type(x, y, SOLID_CELL)
                 or self.is_type(x-1, y, SOLID_CELL)):
                    self.v_x[y][x] = 0.0
                    continue

                pl = self.get_pressure(x-1, y)
                pr = self.get_pressure(x, y)
                self.v_x[y][x] -= k * (pr - pl)

        for y in range(len(self.v_y)):
            for x in range(len(self.v_y[y])):
                if self.is_type(x, y, SOLID_CELL) or self.is_type(x, y - 1, SOLID_CELL):
                    self.v_y[y][x] = 0.0
                    continue

                pt = self.get_pressure(x, y-1)
                pb = self.get_pressure(x, y)
                self.v_y[y][x] -= k * (pt - pb)
