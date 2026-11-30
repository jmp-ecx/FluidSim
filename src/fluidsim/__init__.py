from simulator import *

import pygame as pg

import math

STEPS_PER_SECOND = 180
TIMESTEP = 1 / STEPS_PER_SECOND

WIDTH = 64
HEIGHT = 48
CELL_SIZE = 16

def handle_mouse_click(grid: Grid, mouse_dict: dict) -> None:
    mx, my = mouse_dict['pos']

    gx = math.floor(mx / CELL_SIZE)
    gy = math.floor(my / CELL_SIZE)

    vel = grid.velocity_at_grid_pt(gx, gy)
    props = grid.cell_props[gy][gx]

    is_solid       = props & SOLID_CELL
    # is_always_left = props & LEFT_ALWAYS

    print(f"({gx}, {gy}) :: <{vel[0]:.4f}, {vel[1]:.4f}> {'SOLID' if is_solid else ''}")

def main() -> None:
    pg.init()

    win = pg.display.set_mode((WIDTH * CELL_SIZE, HEIGHT * CELL_SIZE))
    pg.display.set_caption('Fluid Simulator')
    clock = pg.time.Clock()

    grid = Grid(WIDTH, HEIGHT, CELL_SIZE, TIMESTEP)

    step_start = HEIGHT // 2
    step_width = 20
    for j in range(HEIGHT // 2):
        for i in range(step_width):
            grid.cell_props[step_start + j][i] |= SOLID_CELL
    grid.cell_props[step_start-1][0] |= LEFT_ALWAYS
    grid.cell_props[step_start-2][0] |= LEFT_ALWAYS
    for j in range(HEIGHT):
        grid.cell_props[j][WIDTH-1] |= LEFT_ALWAYS

    db, pb = (4.0, -4.0), (48.0, -48.0)

    run = True
    while run:
        _ = clock.tick(STEPS_PER_SECOND) / 1000
        for e in pg.event.get():
            match e.type:
                case pg.QUIT:
                    run = False
                case pg.MOUSEBUTTONDOWN:
                    handle_mouse_click(grid, e.dict)
                case pg.KEYDOWN:
                    k = e.dict['key']
                    if k == pg.K_ESCAPE:
                        run = False

        if True:
            grid.solve_pressure()
            grid.solve_velocity()

        for y in range(HEIGHT):
            for x in range(WIDTH):
                offset = x*CELL_SIZE, y*CELL_SIZE

                # d = grid.pressure[y][x]
                # col = ((0,0,0)
                #     if d == 0 else (0, 0, min(int(255*d/pb[0]), 255))
                #     if d  > 0 else (0, min(int(255*d/pb[1]), 255), 0))

                d = grid.velocity_at_grid_pt(x, y)
                col = ((0,0,0) if d == 0.0 else
                       (0,min(abs(int(255*d[0])), 255), min(abs(int(255*d[1])), 255)))

                pg.draw.rect(win, col, [*offset, CELL_SIZE, CELL_SIZE])

                if grid.cell_props[y][x] & 0x1:
                    pg.draw.rect(win, (255,0,0), [*offset, CELL_SIZE, CELL_SIZE])

        pg.display.update()

