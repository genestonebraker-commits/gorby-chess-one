"""Draw the 16×16 board with shaded reserve corners and a green central border."""

from pathlib import Path
import argparse

SIZE = 16
FILES = "abcdefghijklmnop"
RESERVE_SIZE = 3
RESERVE_LIGHT = "#e1d9c8"
RESERVE_DARK = "#34363a"
GRASS_GREEN = "#598f36"
OUTLINE_WIDTH = 10
CENTER_SIZE = 8


def square_color(file_index: int, rank_index: int) -> str:
    """Zero-based coordinates, with a1 black like a standard chessboard."""
    if not (0 <= file_index < SIZE and 0 <= rank_index < SIZE):
        raise ValueError("The main board is indexed a1 through p16.")
    return "black" if (file_index + rank_index) % 2 == 0 else "white"


def reserve_corner(file_index: int, rank_index: int) -> str | None:
    """Return the 3×3 reserve corner, with no army mapping implied."""
    square_color(file_index, rank_index)  # validates both coordinates
    west = file_index < RESERVE_SIZE
    east = file_index >= SIZE - RESERVE_SIZE
    south = rank_index < RESERVE_SIZE
    north = rank_index >= SIZE - RESERVE_SIZE
    if not (west or east) or not (south or north):
        return None
    return ("north" if north else "south") + ("west" if west else "east")


def center_outline_geometry(cell: int, border: int):
    """Pixel geometry for an 8×8 perimeter and four corner connectors."""
    center_start = (SIZE - CENTER_SIZE) // 2
    center_end = center_start + CENTER_SIZE
    reserve_near = RESERVE_SIZE
    reserve_far = SIZE - RESERVE_SIZE
    lo, hi = border + center_start * cell, border + center_end * cell
    rlo, rhi = border + reserve_near * cell, border + reserve_far * cell
    return lo, hi, (
        (lo, lo, rlo, rlo), (hi, lo, rhi, rlo),
        (lo, hi, rlo, rhi), (hi, hi, rhi, rhi),
    )


def tile_fill(file_index: int, rank_index: int) -> str:
    light_dark = square_color(file_index, rank_index)
    if reserve_corner(file_index, rank_index) is None:
        return light_dark
    return RESERVE_LIGHT if light_dark == "white" else RESERVE_DARK


def board_svg() -> str:
    cell, border = 48, 40
    width = SIZE * cell + 2 * border
    nodes = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{width}" viewBox="0 0 {width} {width}" role="img" aria-labelledby="title desc">',
        '<title id="title">Four-Way Gorby Chess main board</title>',
        '<desc id="desc">Sixteen columns a through p and sixteen rows 1 through 16, with alternating black and white squares and four shaded three-by-three reserve corners and a thin grass-green border around an unaltered central eight-by-eight checkerboard.</desc>',
        f'<rect width="{width}" height="{width}" fill="#f1f1f1"/>',
        '<g shape-rendering="crispEdges">',
    ]
    for rank in range(SIZE):
        for file in range(SIZE):
            x = border + file * cell
            y = border + (SIZE - 1 - rank) * cell
            nodes.append(f'<rect data-square="{FILES[file]}{rank + 1}" x="{x}" y="{y}" width="{cell}" height="{cell}" fill="{tile_fill(file, rank)}"/>')
    lo, hi, links = center_outline_geometry(cell, border)
    nodes += [
        '</g>',
        f'<g stroke="{GRASS_GREEN}" stroke-width="{OUTLINE_WIDTH}" fill="none" stroke-linecap="round">',
        f'<rect x="{lo}" y="{lo}" width="{hi-lo}" height="{hi-lo}" data-zone="central-eight-by-eight"/>',
    ]
    for x1, y1, x2, y2 in links:
        nodes.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" data-link="reserve-corner"/>')
    nodes.extend([
        f'<rect x="{border}" y="{border}" width="{SIZE * cell}" height="{SIZE * cell}" fill="none" stroke="black" stroke-width="2"/>',
        '</g>',
        '<g fill="black" font-family="DejaVu Sans, sans-serif" font-size="18" font-weight="bold" text-anchor="middle">',
    ])
    for i, name in enumerate(FILES):
        center = border + i * cell + cell // 2
        for y in (26, width - 14):
            nodes.append(f'<text x="{center}" y="{y}">{name}</text>')
        for x in (20, width - 20):
            nodes.append(f'<text x="{x}" y="{center + 6}">{SIZE - i}</text>')
    nodes += ['</g>', '</svg>']
    return "\n".join(nodes) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", nargs="?", default="four_way_main_board.svg")
    args = parser.parse_args()
    Path(args.output).write_text(board_svg(), encoding="utf-8")


if __name__ == "__main__":
    main()
