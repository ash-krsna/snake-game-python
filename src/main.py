
import pygame
import random
import math
import sys

# ==========================================
# NEON SNAKE 2.0 - CONFIGURATION
# ==========================================

pygame.init()

WIDTH, HEIGHT = 1000, 700
CELL = 25
FPS = 60

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("NEON SNAKE 2.0")
clock = pygame.time.Clock()

# Colors
BG = (8, 10, 24)
CYAN = (0, 240, 255)
BLUE = (30, 100, 255)
PURPLE = (170, 60, 255)
PINK = (255, 50, 160)
WHITE = (240, 250, 255)
MUTED = (100, 125, 155)

# Fonts
font_big = pygame.font.SysFont("arial", 64, bold=True)
font_medium = pygame.font.SysFont("arial", 30, bold=True)
font_small = pygame.font.SysFont("arial", 19)
font_tiny = pygame.font.SysFont("arial", 15)

# Board
BOARD = pygame.Rect(50, 100, 900, 550)
COLS = BOARD.width // CELL
ROWS = BOARD.height // CELL

# Game states
MENU = "menu"
PLAYING = "playing"
PAUSED = "paused"
GAME_OVER = "game_over"

state = MENU
score = 0
high_score = 0
move_delay = 115
move_timer = 0

# Snake
snake = []
direction = (1, 0)
next_direction = (1, 0)
food = (10, 10)

# Effects
particles = []
stars = []
food_animation = 0

# ==========================================
# HELPERS
# ==========================================

def draw_text(surface, text, font, color, center):
    image = font.render(text, True, color)
    rect = image.get_rect(center=center)
    surface.blit(image, rect)


def cell_center(position):
    x, y = position
    return (
        BOARD.x + x * CELL + CELL // 2,
        BOARD.y + y * CELL + CELL // 2
    )


def create_stars():
    for _ in range(85):
        stars.append([
            random.randrange(WIDTH),
            random.randrange(HEIGHT),
            random.uniform(0.2, 1.0),
            random.randint(1, 2)
        ])


def draw_background():
    screen.fill(BG)

    # Subtle grid
    for x in range(0, WIDTH, 50):
        pygame.draw.line(screen, (13, 20, 42), (x, 0), (x, HEIGHT))

    for y in range(0, HEIGHT, 50):
        pygame.draw.line(screen, (13, 20, 42), (0, y), (WIDTH, y))

    # Animated stars
    for star in stars:
        star[1] += star[2]

        if star[1] > HEIGHT:
            star[1] = 0
            star[0] = random.randrange(WIDTH)

        pygame.draw.circle(
            screen,
            (35, 75, 110),
            (int(star[0]), int(star[1])),
            star[3]
        )


def draw_glow(surface, position, radius, color):
    glow = pygame.Surface(
        (radius * 6, radius * 6),
        pygame.SRCALPHA
    )

    center = (radius * 3, radius * 3)

    for i in range(5, 0, -1):
        alpha = int(12 + (5 - i) * 9)
        pygame.draw.circle(
            glow,
            (*color, alpha),
            center,
            radius + i * 5
        )

    pygame.draw.circle(glow, (*color, 255), center, radius)

    surface.blit(
        glow,
        (position[0] - radius * 3, position[1] - radius * 3),
        special_flags=pygame.BLEND_RGBA_ADD
    )


def draw_panel(rect, border_color=(25, 90, 120)):
    panel = pygame.Surface(rect.size, pygame.SRCALPHA)
    pygame.draw.rect(
        panel,
        (12, 20, 42, 225),
        panel.get_rect(),
        border_radius=18
    )
    pygame.draw.rect(
        panel,
        (*border_color, 180),
        panel.get_rect(),
        2,
        border_radius=18
    )
    screen.blit(panel, rect.topleft)


# ==========================================
# GAME LOGIC
# ==========================================

def spawn_food():
    while True:
        position = (
            random.randrange(COLS),
            random.randrange(ROWS)
        )
        if position not in snake:
            return position


def reset_game():
    global snake, direction, next_direction
    global food, score, move_delay, move_timer, particles

    snake = [
        (COLS // 2, ROWS // 2),
        (COLS // 2 - 1, ROWS // 2),
        (COLS // 2 - 2, ROWS // 2)
    ]

    direction = (1, 0)
    next_direction = (1, 0)

    score = 0
    move_delay = 115
    move_timer = 0
    particles = []

    food = spawn_food()


def create_particles(position, color, amount=15):
    for _ in range(amount):
        angle = random.uniform(0, math.tau)
        speed = random.uniform(1, 4)

        particles.append({
            "x": position[0],
            "y": position[1],
            "vx": math.cos(angle) * speed,
            "vy": math.sin(angle) * speed,
            "life": random.randint(20, 40),
            "color": color,
            "size": random.randint(2, 5)
        })


def update_particles():
    for particle in particles[:]:
        particle["x"] += particle["vx"]
        particle["y"] += particle["vy"]
        particle["life"] -= 1
        particle["size"] *= 0.96

        if particle["life"] <= 0:
            particles.remove(particle)


def draw_particles():
    for particle in particles:
        alpha = max(0, min(255, particle["life"] * 7))
        size = max(1, int(particle["size"]))

        particle_surface = pygame.Surface(
            (size * 2 + 2, size * 2 + 2),
            pygame.SRCALPHA
        )

        pygame.draw.circle(
            particle_surface,
            (*particle["color"], alpha),
            (size + 1, size + 1),
            size
        )

        screen.blit(
            particle_surface,
            (int(particle["x"] - size), int(particle["y"] - size))
        )


def move_snake():
    global snake, direction, food, score
    global high_score, move_delay, state

    direction = next_direction

    head = (
        snake[0][0] + direction[0],
        snake[0][1] + direction[1]
    )

    eating = head == food
    body_to_check = snake if eating else snake[:-1]

    # Wall collision
    if not (0 <= head[0] < COLS and 0 <= head[1] < ROWS):
        state = GAME_OVER
        create_particles(cell_center(snake[0]), PINK, 30)
        return

    # Self collision
    if head in body_to_check:
        state = GAME_OVER
        create_particles(cell_center(snake[0]), PINK, 30)
        return

    snake.insert(0, head)

    if eating:
        score += 10
        high_score = max(high_score, score)

        create_particles(cell_center(food), CYAN, 25)
        food = spawn_food()

        move_delay = max(55, 115 - (score // 50) * 5)
    else:
        snake.pop()


# ==========================================
# DRAWING
# ==========================================

def draw_board():
    board_surface = pygame.Surface(BOARD.size, pygame.SRCALPHA)

    pygame.draw.rect(
        board_surface,
        (8, 16, 34, 220),
        board_surface.get_rect(),
        border_radius=15
    )

    # Board grid
    for x in range(0, BOARD.width, CELL):
        pygame.draw.line(
            board_surface,
            (18, 37, 60),
            (x, 0),
            (x, BOARD.height)
        )

    for y in range(0, BOARD.height, CELL):
        pygame.draw.line(
            board_surface,
            (18, 37, 60),
            (0, y),
            (BOARD.width, y)
        )

    screen.blit(board_surface, BOARD.topleft)

    pygame.draw.rect(
        screen,
        (0, 180, 220),
        BOARD,
        2,
        border_radius=15
    )


def draw_snake():
    # Body glow and segments
    for i, segment in enumerate(reversed(snake)):
        index = len(snake) - 1 - i
        x, y = cell_center(segment)

        ratio = index / max(1, len(snake))

        color = (
            int(0 + ratio * 30),
            int(220 - ratio * 100),
            int(255 - ratio * 50)
        )

        if index == 0:
            color = WHITE
            draw_glow(screen, (x, y), 12, CYAN)

        rect = pygame.Rect(
            BOARD.x + segment[0] * CELL + 3,
            BOARD.y + segment[1] * CELL + 3,
            CELL - 6,
            CELL - 6
        )

        pygame.draw.rect(
            screen,
            color,
            rect,
            border_radius=8
        )

        # Highlight
        pygame.draw.line(
            screen,
            (170, 255, 255),
            (rect.x + 5, rect.y + 4),
            (rect.right - 5, rect.y + 4),
            2
        )

    # Eyes
    if snake:
        x, y = cell_center(snake[0])
        dx, dy = direction

        if dx != 0:
            eye_positions = [
                (x + dx * 4, y - 5),
                (x + dx * 4, y + 5)
            ]
        else:
            eye_positions = [
                (x - 5, y + dy * 4),
                (x + 5, y + dy * 4)
            ]

        for eye in eye_positions:
            pygame.draw.circle(screen, (5, 15, 30), eye, 2)


def draw_food():
    global food_animation

    food_animation += 0.08

    x, y = cell_center(food)
    pulse = math.sin(food_animation) * 3

    draw_glow(screen, (x, y), int(8 + pulse), PINK)

    pygame.draw.circle(
        screen,
        PINK,
        (x, y),
        int(9 + pulse)
    )

    pygame.draw.circle(
        screen,
        WHITE,
        (x - 3, y - 3),
        3
    )


def draw_hud():
    draw_panel(pygame.Rect(50, 20, 250, 65))
    draw_panel(pygame.Rect(375, 20, 250, 65))
    draw_panel(pygame.Rect(700, 20, 250, 65))

    draw_text(screen, "SCORE", font_tiny, MUTED, (90, 42))
    draw_text(screen, str(score), font_medium, CYAN, (205, 52))

    draw_text(screen, "HIGH SCORE", font_tiny, MUTED, (435, 42))
    draw_text(screen, str(high_score), font_medium, PURPLE, (555, 52))

    draw_text(screen, "SPEED", font_tiny, MUTED, (740, 42))
    speed = int(115 / move_delay * 100)
    draw_text(screen, f"{speed}%", font_medium, PINK, (850, 52))


def draw_footer():
    draw_text(
        screen,
        "MOVE  WASD / ARROW KEYS",
        font_tiny,
        MUTED,
        (260, 677)
    )

    draw_text(
        screen,
        "PAUSE  SPACE",
        font_tiny,
        MUTED,
        (740, 677)
    )


def draw_menu():
    draw_text(screen, "NEON", font_big, CYAN, (WIDTH // 2, 215))
    draw_text(screen, "SNAKE", font_big, PURPLE, (WIDTH // 2, 285))

    draw_text(
        screen,
        "THE CLASSIC GAME. REIMAGINED.",
        font_small,
        MUTED,
        (WIDTH // 2, 345)
    )

    button = pygame.Rect(WIDTH // 2 - 120, 410, 240, 65)

    pygame.draw.rect(screen, (10, 35, 60), button, border_radius=14)
    pygame.draw.rect(screen, CYAN, button, 2, border_radius=14)

    draw_text(screen, "START GAME", font_medium, WHITE, button.center)

    draw_text(
        screen,
        "PRESS ENTER TO START",
        font_tiny,
        MUTED,
        (WIDTH // 2, 510)
    )


def draw_overlay(title, subtitle, color):
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    overlay.fill((3, 5, 15, 190))
    screen.blit(overlay, (0, 0))

    panel = pygame.Rect(WIDTH // 2 - 230, 230, 460, 240)
    draw_panel(panel, color)

    draw_text(screen, title, font_big, color, (WIDTH // 2, 300))
    draw_text(screen, subtitle, font_small, WHITE, (WIDTH // 2, 365))

    draw_text(
        screen,
        "PRESS ENTER TO CONTINUE",
        font_tiny,
        MUTED,
        (WIDTH // 2, 425)
    )


# ==========================================
# MAIN LOOP
# ==========================================

create_stars()
reset_game()

running = True

while running:
    dt = clock.tick(FPS)
    move_timer += dt

    # Events
    for event in pygame.event.get():

        if event.type == pygame.QUIT:
            running = False

        if event.type == pygame.KEYDOWN:

            if state == MENU:
                if event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    reset_game()
                    state = PLAYING

            elif state == PLAYING:

                if event.key in (pygame.K_UP, pygame.K_w):
                    if direction != (0, 1):
                        next_direction = (0, -1)

                elif event.key in (pygame.K_DOWN, pygame.K_s):
                    if direction != (0, -1):
                        next_direction = (0, 1)

                elif event.key in (pygame.K_LEFT, pygame.K_a):
                    if direction != (1, 0):
                        next_direction = (-1, 0)

                elif event.key in (pygame.K_RIGHT, pygame.K_d):
                    if direction != (-1, 0):
                        next_direction = (1, 0)

                elif event.key == pygame.K_SPACE:
                    state = PAUSED

            elif state == PAUSED:
                if event.key == pygame.K_SPACE:
                    state = PLAYING
                elif event.key == pygame.K_ESCAPE:
                    state = MENU

            elif state == GAME_OVER:
                if event.key == pygame.K_RETURN:
                    reset_game()
                    state = PLAYING
                elif event.key == pygame.K_ESCAPE:
                    state = MENU

            if event.key == pygame.K_ESCAPE and state == PLAYING:
                state = PAUSED

    # Update
    if state == PLAYING:
        if move_timer >= move_delay:
            move_snake()
            move_timer = 0

    update_particles()

    # Render
    draw_background()

    if state == MENU:
        draw_menu()

    else:
        draw_board()
        draw_food()
        draw_snake()
        draw_hud()
        draw_footer()
        draw_particles()

        if state == PAUSED:
            draw_overlay("PAUSED", "Take a breath. Your snake is waiting.", PURPLE)

        elif state == GAME_OVER:
            draw_overlay("GAME OVER", f"FINAL SCORE: {score}", PINK)

    pygame.display.flip()

pygame.quit()
sys.exit()
