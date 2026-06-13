import pygame
import random
import os
import sys

# ── Constants ──────────────────────────────────────────────
WINDOW_WIDTH  = 400
WINDOW_HEIGHT = 700
GRID_COLS     = 10
GRID_ROWS     = 20
CELL_SIZE     = 30
GRID_WIDTH    = GRID_COLS * CELL_SIZE   # 300
GRID_HEIGHT   = GRID_ROWS * CELL_SIZE   # 600
GRID_X        = 0
GRID_Y        = 60
FPS           = 60

# Colors
BLACK       = (0, 0, 0)
WHITE       = (255, 255, 255)
GRAY        = (40, 40, 40)
LIGHT_GRAY  = (80, 80, 80)
CYAN        = (0, 255, 255)
YELLOW      = (255, 255, 0)
PURPLE      = (128, 0, 128)
GREEN       = (0, 255, 0)
RED         = (255, 0, 0)
BLUE        = (0, 0, 255)
ORANGE      = (255, 165, 0)

# ── Piece definitions ──────────────────────────────────────
PIECE_DEFS = {
    'I': {'shape': [[0, 0, 0, 0],
                    [1, 1, 1, 1],
                    [0, 0, 0, 0],
                    [0, 0, 0, 0]], 'color': CYAN},
    'O': {'shape': [[1, 1],
                    [1, 1]],          'color': YELLOW},
    'T': {'shape': [[0, 1, 0],
                    [1, 1, 1],
                    [0, 0, 0]],       'color': PURPLE},
    'S': {'shape': [[0, 1, 1],
                    [1, 1, 0],
                    [0, 0, 0]],       'color': GREEN},
    'Z': {'shape': [[1, 1, 0],
                    [0, 1, 1],
                    [0, 0, 0]],       'color': RED},
    'J': {'shape': [[1, 0, 0],
                    [1, 1, 1],
                    [0, 0, 0]],       'color': BLUE},
    'L': {'shape': [[0, 0, 1],
                    [1, 1, 1],
                    [0, 0, 0]],       'color': ORANGE},
}

PIECE_NAMES = list(PIECE_DEFS.keys())

# ── Helper: matrix rotation ────────────────────────────────
def rotate_matrix(matrix):
    """Rotate a 2D matrix 90 degrees clockwise."""
    size = len(matrix)
    return [[matrix[size - 1 - j][i] for j in range(size)] for i in range(size)]


def generate_rotations(shape):
    """Generate all 4 rotation states for a shape."""
    rotations = [shape]
    cur = shape
    for _ in range(3):
        cur = rotate_matrix(cur)
        rotations.append(cur)
    return rotations

# ── Piece class ────────────────────────────────────────────
class Piece:
    def __init__(self, piece_type):
        self.type = piece_type
        self.color = PIECE_DEFS[piece_type]['color']
        base_shape = PIECE_DEFS[piece_type]['shape']
        self.rotations = generate_rotations(base_shape)
        self.rotation_index = 0
        shape = self.rotations[0]
        self.col = GRID_COLS // 2 - len(shape[0]) // 2
        self.row = 0

    def get_shape(self):
        return self.rotations[self.rotation_index]

    def get_rotated_shape(self):
        return self.rotations[(self.rotation_index + 1) % 4]

    def rotate(self):
        self.rotation_index = (self.rotation_index + 1) % 4

# ── Grid class ─────────────────────────────────────────────
class Grid:
    def __init__(self):
        self.cells = [[None for _ in range(GRID_COLS)] for _ in range(GRID_ROWS)]

    def valid(self, piece, dr=0, dc=0, shape=None):
        """Check if piece placement is valid (no collision)."""
        if shape is None:
            shape = piece.get_shape()
        for r in range(len(shape)):
            for c in range(len(shape[0])):
                if not shape[r][c]:
                    continue
                nr = piece.row + r + dr
                nc = piece.col + c + dc
                if nc < 0 or nc >= GRID_COLS or nr >= GRID_ROWS:
                    return False
                if nr >= 0 and self.cells[nr][nc] is not None:
                    return False
        return True

    def lock(self, piece):
        shape = piece.get_shape()
        for r in range(len(shape)):
            for c in range(len(shape[0])):
                if shape[r][c]:
                    nr = piece.row + r
                    nc = piece.col + c
                    if nr >= 0:
                        self.cells[nr][nc] = piece.color

    def ghost_row(self, piece):
        """Return the row where the piece would land after hard drop."""
        row = piece.row
        while self.valid(piece, dr=row - piece.row + 1):
            row += 1
        return row

    def full_lines(self):
        return [r for r in range(GRID_ROWS)
                if all(self.cells[r][c] is not None for c in range(GRID_COLS))]

    def remove_lines(self, lines):
        for line in sorted(lines, reverse=True):
            del self.cells[line]
            self.cells.insert(0, [None for _ in range(GRID_COLS)])

# ── Main Tetris class ──────────────────────────────────────
class Tetris:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        pygame.display.set_caption("TETRIS")
        self.clock = pygame.time.Clock()
        self.font       = pygame.font.Font(None, 36)
        self.small_font = pygame.font.Font(None, 24)
        self.big_font   = pygame.font.Font(None, 72)
        self.high_score = 0
        self.load_high_score()
        self.reset_game()
        self.state = 'title'   # title, playing, paused, line_flash, game_over

    # ── Persistence ────────────────────────────────────────
    def load_high_score(self):
        try:
            with open('highscore.txt', 'r') as f:
                self.high_score = int(f.read().strip())
        except Exception:
            self.high_score = 0

    def save_high_score(self):
        try:
            with open('highscore.txt', 'w') as f:
                f.write(str(self.high_score))
        except Exception:
            pass

    # ── Game state ─────────────────────────────────────────
    def reset_game(self):
        self.grid          = Grid()
        self.score         = 0
        self.level         = 1
        self.lines_cleared = 0
        self.bag           = []
        self.next_type     = None
        self.current_piece  = None
        self.fall_timer     = 0
        self.flash_lines    = []
        self.flash_timer    = 0
        self.spawn_piece()

    def fall_speed(self):
        return max(50, int(800 * (0.9 ** (self.level - 1))))

    # ── 7-bag randomizer ───────────────────────────────────
    def _pull_bag(self):
        if not self.bag:
            self.bag = PIECE_NAMES[:]
            random.shuffle(self.bag)
        return self.bag.pop()

    def spawn_piece(self):
        if self.next_type is None:
            self.next_type = self._pull_bag()
        piece_type = self.next_type
        self.next_type = self._pull_bag()
        self.current_piece = Piece(piece_type)

    # ── Movement ───────────────────────────────────────────
    def move(self, dr, dc):
        if self.grid.valid(self.current_piece, dr=dr, dc=dc):
            self.current_piece.row += dr
            self.current_piece.col += dc
            return True
        return False

    def rotate(self):
        shape = self.current_piece.get_rotated_shape()
        # Try original position, then wall kicks
        for kick in [0, -1, 1, -2, 2]:
            if self.grid.valid(self.current_piece, dc=kick, shape=shape):
                self.current_piece.col += kick
                self.current_piece.rotate()
                return True
        return False

    def hard_drop(self):
        gr = self.grid.ghost_row(self.current_piece)
        self.current_piece.row = gr
        self.lock_and_clear()

    # ── Lock / clear / flash ───────────────────────────────
    def lock_and_clear(self):
        self.grid.lock(self.current_piece)
        lines = self.grid.full_lines()
        if lines:
            self.flash_lines = lines
            self.flash_timer = 300
            self.state = 'line_flash'
        else:
            self._after_clear([])

    def _after_clear(self, lines):
        if lines:
            self.grid.remove_lines(lines)
            pts = {1: 100, 2: 300, 3: 500, 4: 800}
            self.score += pts.get(len(lines), 0) * self.level
            self.lines_cleared += len(lines)
            self.level = self.lines_cleared // 10 + 1
        self.flash_lines = []
        self.spawn_piece()
        if not self.grid.valid(self.current_piece):
            self.state = 'game_over'
            if self.score > self.high_score:
                self.high_score = self.score
                self.save_high_score()

    # ── Event handling ─────────────────────────────────────
    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False

            if event.type == pygame.KEYDOWN:
                if self.state == 'title':
                    if event.key == pygame.K_RETURN:
                        self.reset_game()
                        self.state = 'playing'
                    elif event.key == pygame.K_ESCAPE:
                        return False

                elif self.state == 'playing':
                    if event.key == pygame.K_LEFT:
                        self.move(0, -1)
                    elif event.key == pygame.K_RIGHT:
                        self.move(0, 1)
                    elif event.key == pygame.K_DOWN:
                        self.move(1, 0)
                    elif event.key == pygame.K_UP:
                        self.rotate()
                    elif event.key == pygame.K_SPACE:
                        self.hard_drop()
                    elif event.key == pygame.K_p:
                        self.state = 'paused'

                elif self.state == 'paused':
                    if event.key == pygame.K_p:
                        self.state = 'playing'
                    elif event.key == pygame.K_ESCAPE:
                        return False

                elif self.state == 'game_over':
                    if event.key == pygame.K_r:
                        self.reset_game()
                        self.state = 'playing'
                    elif event.key == pygame.K_ESCAPE:
                        return False

        return True

    # ── Update ─────────────────────────────────────────────
    def update(self, dt):
        if self.state == 'line_flash':
            self.flash_timer -= dt
            if self.flash_timer <= 0:
                self._after_clear(self.flash_lines)
                self.state = 'playing'
            return

        if self.state != 'playing':
            return

        self.fall_timer += dt
        if self.fall_timer >= self.fall_speed():
            self.fall_timer = 0
            if not self.move(1, 0):
                self.lock_and_clear()

    # ── Drawing ────────────────────────────────────────────
    def _cell_rect(self, col, row):
        return pygame.Rect(GRID_X + col * CELL_SIZE,
                           GRID_Y + row * CELL_SIZE,
                           CELL_SIZE, CELL_SIZE)

    def draw_grid(self):
        for row in range(GRID_ROWS):
            for col in range(GRID_COLS):
                rect = self._cell_rect(col, row)
                cell = self.grid.cells[row][col]
                if cell:
                    if self.state == 'line_flash' and row in self.flash_lines:
                        pygame.draw.rect(self.screen, WHITE, rect)
                    else:
                        pygame.draw.rect(self.screen, cell, rect)
                        # 3D highlight on inner border
                        inner = rect.inflate(-6, -6)
                        lighter = tuple(min(255, c + 50) for c in cell)
                        pygame.draw.rect(self.screen, lighter, inner, 2)
                pygame.draw.rect(self.screen, LIGHT_GRAY, rect, 1)

    def draw_piece(self, piece, ghost=False):
        if piece is None:
            return
        shape = piece.get_shape()
        for r in range(len(shape)):
            for c in range(len(shape[0])):
                if not shape[r][c]:
                    continue
                rect = self._cell_rect(piece.col + c, piece.row + r)
                if ghost:
                    s = pygame.Surface((CELL_SIZE, CELL_SIZE), pygame.SRCALPHA)
                    s.fill((*piece.color, 50))
                    self.screen.blit(s, rect.topleft)
                    pygame.draw.rect(self.screen, piece.color, rect, 1)
                else:
                    pygame.draw.rect(self.screen, piece.color, rect)
                    inner = rect.inflate(-6, -6)
                    lighter = tuple(min(255, c + 50) for c in piece.color)
                    pygame.draw.rect(self.screen, lighter, inner, 2)

    def draw_ghost(self):
        if self.current_piece is None or self.state == 'game_over':
            return
        gr = self.grid.ghost_row(self.current_piece)
        if gr == self.current_piece.row:
            return
        shape = self.current_piece.get_shape()
        for r in range(len(shape)):
            for c in range(len(shape[0])):
                if not shape[r][c]:
                    continue
                rect = self._cell_rect(self.current_piece.col + c, gr + r)
                s = pygame.Surface((CELL_SIZE, CELL_SIZE), pygame.SRCALPHA)
                s.fill((*self.current_piece.color, 40))
                self.screen.blit(s, rect.topleft)
                pygame.draw.rect(self.screen, self.current_piece.color, rect, 1)

    def draw_next_piece(self):
        if self.next_type is None:
            return
        label = self.small_font.render("NEXT:", True, WHITE)
        self.screen.blit(label, (GRID_X + GRID_WIDTH + 15, GRID_Y))

        shape = PIECE_DEFS[self.next_type]['shape']
        color = PIECE_DEFS[self.next_type]['color']
        px = GRID_X + GRID_WIDTH + 15
        py = GRID_Y + 30
        for r in range(len(shape)):
            for c in range(len(shape[0])):
                if not shape[r][c]:
                    continue
                rect = pygame.Rect(px + c * (CELL_SIZE - 5),
                                   py + r * (CELL_SIZE - 5),
                                   CELL_SIZE - 5, CELL_SIZE - 5)
                pygame.draw.rect(self.screen, color, rect)
                pygame.draw.rect(self.screen, LIGHT_GRAY, rect, 1)

    def draw_ui(self):
        self.screen.blit(self.small_font.render(f"SCORE: {self.score}", True, WHITE), (10, 10))
        self.screen.blit(self.small_font.render(f"LEVEL: {self.level}", True, WHITE), (10, 35))
        self.screen.blit(self.small_font.render(f"HIGH:  {self.high_score}", True, WHITE),
                         (GRID_X + GRID_WIDTH + 15, 170))

    def draw_pause_overlay(self):
        overlay = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        self.screen.blit(overlay, (0, 0))
        text = self.big_font.render("PAUSED", True, WHITE)
        r = text.get_rect(center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2))
        self.screen.blit(text, r)

    def draw_title_screen(self):
        self.screen.fill(BLACK)
        t1 = self.big_font.render("TETRIS", True, WHITE)
        r1 = t1.get_rect(center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2 - 50))
        self.screen.blit(t1, r1)
        t2 = self.font.render("Press ENTER to start", True, WHITE)
        r2 = t2.get_rect(center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2 + 30))
        self.screen.blit(t2, r2)

    def draw_game_over_overlay(self):
        overlay = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 200))
        self.screen.blit(overlay, (0, 0))

        lines = [
            self.big_font.render("GAME OVER", True, WHITE),
            self.font.render(f"Score: {self.score}", True, WHITE),
            self.font.render(f"High Score: {self.high_score}", True, WHITE),
            self.small_font.render("R = Restart    ESC = Quit", True, WHITE),
        ]
        y = WINDOW_HEIGHT // 2 - 60
        for text in lines:
            r = text.get_rect(center=(WINDOW_WIDTH // 2, y))
            self.screen.blit(text, r)
            y += 35

    def draw(self):
        self.screen.fill(BLACK)

        if self.state == 'title':
            self.draw_title_screen()
            pygame.display.flip()
            return

        self.draw_grid()
        self.draw_ui()
        self.draw_next_piece()
        self.draw_ghost()
        self.draw_piece(self.current_piece)

        if self.state == 'paused':
            self.draw_pause_overlay()
        elif self.state == 'game_over':
            self.draw_game_over_overlay()

        pygame.display.flip()

    # ── Main loop ──────────────────────────────────────────
    def run(self):
        running = True
        while running:
            dt = self.clock.tick(FPS)
            running = self.handle_events()
            self.update(dt)
            self.draw()
        pygame.quit()
        sys.exit()


if __name__ == '__main__':
    game = Tetris()
    game.run()
