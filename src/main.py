
import pygame
import moderngl
import numpy as np
import random
import math
import sys

# =========================================================
# NEON SNAKE 3D
# =========================================================

pygame.init()

WIDTH, HEIGHT = 1100, 750
FPS = 60

pygame.display.gl_set_attribute(pygame.GL_DEPTH_SIZE, 24)
pygame.display.gl_set_attribute(pygame.GL_DOUBLEBUFFER, 1)

pygame.display.set_mode(
    (WIDTH, HEIGHT),
    pygame.OPENGL | pygame.DOUBLEBUF
)

pygame.display.set_caption("NEON SNAKE 3D")

clock = pygame.time.Clock()

ctx = moderngl.create_context()
ctx.enable(moderngl.DEPTH_TEST)

# =========================================================
# COLORS
# =========================================================

CYAN = (0, 240, 255)
PURPLE = (180, 70, 255)
PINK = (255, 40, 150)
WHITE = (245, 255, 255)
MUTED = (130, 160, 190)

# =========================================================
# GAME SETTINGS
# =========================================================

COLS = 20
ROWS = 14

snake = []
direction = (1, 0)
next_direction = (1, 0)

food = (10, 7)

score = 0
high_score = 0

move_delay = 0.14
move_timer = 0

animation = 0.0
state = "menu"

vertices = []

# =========================================================
# FONTS
# =========================================================

font_big = pygame.font.SysFont("arial", 65, bold=True)
font_medium = pygame.font.SysFont("arial", 30, bold=True)
font_small = pygame.font.SysFont("arial", 19)
font_tiny = pygame.font.SysFont("arial", 15)

# =========================================================
# MATRIX FUNCTIONS
# =========================================================

def normalize(v):
    length = np.linalg.norm(v)

    if length == 0:
        return v

    return v / length


def perspective(fov, aspect, near, far):

    f = 1.0 / math.tan(math.radians(fov) / 2)

    return np.array([
        [f / aspect, 0, 0, 0],
        [0, f, 0, 0],
        [0, 0, (far + near) / (near - far),
         (2 * far * near) / (near - far)],
        [0, 0, -1, 0]
    ], dtype="f4")


def look_at(eye, target, up):

    f = normalize(target - eye)
    s = normalize(np.cross(f, up))
    u = np.cross(s, f)

    matrix = np.identity(4, dtype="f4")

    matrix[0, :3] = s
    matrix[1, :3] = u
    matrix[2, :3] = -f

    matrix[0, 3] = -np.dot(s, eye)
    matrix[1, 3] = -np.dot(u, eye)
    matrix[2, 3] = np.dot(f, eye)

    return matrix


def world_position(x, z, y=0):

    return (
        x - COLS / 2 + 0.5,
        y,
        z - ROWS / 2 + 0.5
    )


# =========================================================
# 3D SHADERS
# =========================================================

vertex_shader = """
#version 330

in vec3 in_position;
in vec3 in_normal;
in vec3 in_color;

uniform mat4 mvp;

out vec3 frag_normal;
out vec3 frag_color;
out vec3 frag_position;

void main() {

    gl_Position = mvp * vec4(in_position, 1.0);

    frag_normal = normalize(in_normal);
    frag_color = in_color;
    frag_position = in_position;
}
"""

fragment_shader = """
#version 330

in vec3 frag_normal;
in vec3 frag_color;
in vec3 frag_position;

uniform vec3 camera_position;

out vec4 color;

void main() {

    vec3 normal = normalize(frag_normal);

    vec3 light_direction =
        normalize(vec3(-0.5, 1.0, 0.5));

    float diffuse =
        max(dot(normal, light_direction), 0.0);

    float lighting = 0.45 + diffuse * 0.75;

    vec3 view_direction =
        normalize(camera_position - frag_position);

    float rim = pow(
        1.0 - max(dot(normal, view_direction), 0.0),
        2.5
    );

    vec3 final_color = frag_color * lighting;

    final_color += frag_color * rim * 0.55;

    color = vec4(final_color, 1.0);
}
"""

program = ctx.program(
    vertex_shader=vertex_shader,
    fragment_shader=fragment_shader
)

vertex_buffer = ctx.buffer(reserve=2 * 1024 * 1024)

vao = ctx.vertex_array(
    program,
    [
        (
            vertex_buffer,
            "3f 3f 3f",
            "in_position",
            "in_normal",
            "in_color"
        )
    ]
)

# =========================================================
# 2D TEXT SHADERS
# =========================================================

text_vertex_shader = """
#version 330

in vec2 in_position;
in vec2 in_uv;

out vec2 uv;

void main() {
    gl_Position = vec4(in_position, 0.0, 1.0);
    uv = in_uv;
}
"""

text_fragment_shader = """
#version 330

uniform sampler2D text_texture;

in vec2 uv;

out vec4 color;

void main() {
    color = texture(text_texture, uv);
}
"""

text_program = ctx.program(
    vertex_shader=text_vertex_shader,
    fragment_shader=text_fragment_shader
)

text_buffer = ctx.buffer(reserve=144)

text_vao = ctx.vertex_array(
    text_program,
    [
        (
            text_buffer,
            "2f 2f",
            "in_position",
            "in_uv"
        )
    ]
)

text_cache = {}

# =========================================================
# TEXT RENDERING
# =========================================================

def draw_text(text, x, y, color, font):

    key = (text, color, font.get_height(), font.get_bold())

    if key not in text_cache:

        surface = font.render(text, True, color)

        texture = ctx.texture(
            surface.get_size(),
            4,
            pygame.image.tostring(surface, "RGBA", True)
        )

        texture.filter = (
            moderngl.LINEAR,
            moderngl.LINEAR
        )

        text_cache[key] = (
            texture,
            surface.get_width(),
            surface.get_height()
        )

    texture, width, height = text_cache[key]

    left = 2 * x / WIDTH - 1
    right = 2 * (x + width) / WIDTH - 1

    top = 1 - 2 * y / HEIGHT
    bottom = 1 - 2 * (y + height) / HEIGHT

    vertices_2d = np.array([
        left, bottom, 0, 0,
        right, bottom, 1, 0,
        right, top, 1, 1,

        left, bottom, 0, 0,
        right, top, 1, 1,
        left, top, 0, 1
    ], dtype="f4")

    text_buffer.write(vertices_2d.tobytes())

    texture.use(0)
    text_program["text_texture"].value = 0

    ctx.disable(moderngl.DEPTH_TEST)
    ctx.enable(moderngl.BLEND)

    ctx.blend_func = (
        moderngl.SRC_ALPHA,
        moderngl.ONE_MINUS_SRC_ALPHA
    )

    text_vao.render(moderngl.TRIANGLES)

    ctx.disable(moderngl.BLEND)
    ctx.enable(moderngl.DEPTH_TEST)


def centered_text(text, y, color, font):

    width = font.size(text)[0]

    draw_text(
        text,
        (WIDTH - width) // 2,
        y,
        color,
        font
    )


# =========================================================
# 3D GEOMETRY
# =========================================================

def triangle(a, b, c, color, normal):

    for point in (a, b, c):

        vertices.extend([
            point[0], point[1], point[2],
            normal[0], normal[1], normal[2],
            color[0], color[1], color[2]
        ])


def quad(a, b, c, d, color, normal):

    triangle(a, b, c, color, normal)
    triangle(a, c, d, color, normal)


def add_box(position, size, color):

    x, y, z = position

    sx, sy, sz = [v / 2 for v in size]

    p000 = (x-sx, y-sy, z-sz)
    p001 = (x-sx, y-sy, z+sz)
    p010 = (x-sx, y+sy, z-sz)
    p011 = (x-sx, y+sy, z+sz)

    p100 = (x+sx, y-sy, z-sz)
    p101 = (x+sx, y-sy, z+sz)
    p110 = (x+sx, y+sy, z-sz)
    p111 = (x+sx, y+sy, z+sz)

    quad(p001, p101, p111, p011, color, (0, 0, 1))
    quad(p100, p000, p010, p110, color, (0, 0, -1))

    quad(p000, p001, p011, p010, color, (-1, 0, 0))
    quad(p101, p100, p110, p111, color, (1, 0, 0))

    quad(p010, p011, p111, p110, color, (0, 1, 0))
    quad(p000, p100, p101, p001, color, (0, -1, 0))


def add_sphere(position, radius, color):

    rings = 12
    segments = 20

    for i in range(rings):

        theta1 = math.pi * i / rings
        theta2 = math.pi * (i + 1) / rings

        for j in range(segments):

            phi1 = math.tau * j / segments
            phi2 = math.tau * (j + 1) / segments

            def point(theta, phi):

                return (
                    position[0] + radius * math.sin(theta) * math.cos(phi),
                    position[1] + radius * math.cos(theta),
                    position[2] + radius * math.sin(theta) * math.sin(phi)
                )

            a = point(theta1, phi1)
            b = point(theta1, phi2)
            c = point(theta2, phi2)
            d = point(theta2, phi1)

            na = normalize(np.array(a) - np.array(position))
            nb = normalize(np.array(b) - np.array(position))
            nc = normalize(np.array(c) - np.array(position))
            nd = normalize(np.array(d) - np.array(position))

            triangle(a, b, c, color, (na + nb + nc) / 3)
            triangle(a, c, d, color, (na + nc + nd) / 3)


# =========================================================
# GAME LOGIC
# =========================================================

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
    global food, score, move_delay, move_timer
    global state

    snake = [
        (COLS // 2, ROWS // 2),
        (COLS // 2 - 1, ROWS // 2),
        (COLS // 2 - 2, ROWS // 2)
    ]

    direction = (1, 0)
    next_direction = (1, 0)

    score = 0
    move_delay = 0.14
    move_timer = 0

    food = spawn_food()

    state = "playing"


def move_snake():

    global snake, direction, food
    global score, high_score, move_delay, state

    direction = next_direction

    head = (
        snake[0][0] + direction[0],
        snake[0][1] + direction[1]
    )

    eating = head == food

    body = snake if eating else snake[:-1]

    # Wall collision
    if not (
        0 <= head[0] < COLS
        and 0 <= head[1] < ROWS
    ):

        state = "game_over"
        return

    # Self collision
    if head in body:

        state = "game_over"
        return

    snake.insert(0, head)

    if eating:

        score += 10
        high_score = max(high_score, score)

        food = spawn_food()

        move_delay = max(
            0.055,
            0.14 - (score // 50) * 0.008
        )

    else:

        snake.pop()


# =========================================================
# BUILD 3D WORLD
# =========================================================

def build_world():

    global vertices

    vertices = []

    # Main platform
    add_box(
        (0, -0.42, 0),
        (COLS + 0.3, 0.45, ROWS + 0.3),
        (0.025, 0.055, 0.12)
    )

    # Correctly aligned vertical grid
    grid_color = (0.025, 0.20, 0.32)

    for x in range(COLS + 1):

        add_box(
            (
                x - COLS / 2,
                -0.18,
                0
            ),
            (0.018, 0.018, ROWS),
            grid_color
        )

    # Correctly aligned horizontal grid
    for z in range(ROWS + 1):

        add_box(
            (
                0,
                -0.18,
                z - ROWS / 2
            ),
            (COLS, 0.018, 0.018),
            grid_color
        )

    # Arena border
    border_color = (0.0, 0.45, 0.75)

    add_box(
        (0, -0.1, -ROWS / 2),
        (COLS, 0.08, 0.08),
        border_color
    )

    add_box(
        (0, -0.1, ROWS / 2),
        (COLS, 0.08, 0.08),
        border_color
    )

    add_box(
        (-COLS / 2, -0.1, 0),
        (0.08, 0.08, ROWS),
        border_color
    )

    add_box(
        (COLS / 2, -0.1, 0),
        (0.08, 0.08, ROWS),
        border_color
    )

    # Snake body
    for i, segment in enumerate(snake):

        # FIX: world_position returns x, y, z
        x, _, z = world_position(
            segment[0],
            segment[1],
            0.35
        )

        fade = 1 - i / max(1, len(snake))

        color = (
            0.0,
            0.35 + fade * 0.5,
            0.65 + fade * 0.35
        )

        if i == 0:
            color = (0.35, 1.0, 1.0)

        add_box(
            (x, 0.35, z),
            (0.84, 0.75, 0.84),
            color
        )

    # Snake eyes
    hx, _, hz = world_position(
        snake[0][0],
        snake[0][1],
        0.35
    )

    for side in (-1, 1):

        eye_x = hx - direction[0] * 0.18 - direction[1] * side * 0.20
        eye_z = hz - direction[1] * 0.18 + direction[0] * side * 0.20

        add_box(
            (eye_x, 0.75, eye_z),
            (0.10, 0.08, 0.10),
            (1.0, 1.0, 1.0)
        )

    # Floating food orb
    fx, _, fz = world_position(
        food[0],
        food[1],
        0.65
    )

    pulse = math.sin(animation * 3) * 0.08

    add_sphere(
        (fx, 0.65 + pulse, fz),
        0.32 + pulse * 0.3,
        (1.0, 0.04, 0.4)
    )


# =========================================================
# CAMERA AND 3D RENDERING
# =========================================================

def render_3d():

    ctx.clear(
        0.012,
        0.018,
        0.055,
        1.0
    )

    eye = np.array(
        [0, 17, 19],
        dtype="f4"
    )

    target = np.array(
        [0, 0, 0],
        dtype="f4"
    )

    up = np.array(
        [0, 1, 0],
        dtype="f4"
    )

    projection = perspective(
        48,
        WIDTH / HEIGHT,
        0.1,
        100
    )

    view = look_at(
        eye,
        target,
        up
    )

    mvp = projection @ view

    program["mvp"].write(
        mvp.T.tobytes()
    )

    program["camera_position"].value = tuple(eye)

    data = np.array(vertices, dtype="f4")

    vertex_buffer.write(
        data.tobytes()
    )

    vao.render(
        mode=moderngl.TRIANGLES,
        vertices=len(data) // 9
    )


# =========================================================
# HUD
# =========================================================

def render_hud():

    draw_text(
        "NEON SNAKE 3D",
        35,
        25,
        CYAN,
        font_medium
    )

    draw_text(
        f"SCORE: {score}",
        35,
        75,
        WHITE,
        font_small
    )

    draw_text(
        f"BEST: {high_score}",
        35,
        105,
        PURPLE,
        font_small
    )

    draw_text(
        "WASD / ARROWS: MOVE",
        WIDTH - 245,
        30,
        MUTED,
        font_tiny
    )

    draw_text(
        "SPACE: PAUSE",
        WIDTH - 245,
        55,
        MUTED,
        font_tiny
    )


def render_menu():

    centered_text(
        "NEON SNAKE",
        220,
        CYAN,
        font_big
    )

    centered_text(
        "THREE DIMENSIONS. INFINITE CHALLENGE.",
        310,
        MUTED,
        font_small
    )

    centered_text(
        "PRESS ENTER TO START",
        400,
        WHITE,
        font_medium
    )

    centered_text(
        "WASD / ARROW KEYS TO MOVE",
        470,
        MUTED,
        font_small
    )


def render_overlay(title, subtitle, color):

    centered_text(
        title,
        290,
        color,
        font_big
    )

    centered_text(
        subtitle,
        385,
        WHITE,
        font_medium
    )


# =========================================================
# MAIN LOOP
# =========================================================

reset_game()
state = "menu"

running = True

while running:

    dt = clock.tick(FPS) / 1000

    animation += dt
    move_timer += dt

    # ---------------- EVENTS ----------------

    for event in pygame.event.get():

        if event.type == pygame.QUIT:
            running = False

        if event.type == pygame.KEYDOWN:

            if state == "menu":

                if event.key in (
                    pygame.K_RETURN,
                    pygame.K_SPACE
                ):
                    reset_game()

            elif state == "playing":

                if event.key in (
                    pygame.K_UP,
                    pygame.K_w
                ):

                    if direction != (0, 1):
                        next_direction = (0, -1)

                elif event.key in (
                    pygame.K_DOWN,
                    pygame.K_s
                ):

                    if direction != (0, -1):
                        next_direction = (0, 1)

                elif event.key in (
                    pygame.K_LEFT,
                    pygame.K_a
                ):

                    if direction != (1, 0):
                        next_direction = (-1, 0)

                elif event.key in (
                    pygame.K_RIGHT,
                    pygame.K_d
                ):

                    if direction != (-1, 0):
                        next_direction = (1, 0)

                elif event.key == pygame.K_SPACE:

                    state = "paused"

            elif state == "paused":

                if event.key == pygame.K_SPACE:
                    state = "playing"

                elif event.key == pygame.K_ESCAPE:
                    state = "menu"

            elif state == "game_over":

                if event.key == pygame.K_RETURN:
                    reset_game()

                elif event.key == pygame.K_ESCAPE:
                    state = "menu"

            if (
                event.key == pygame.K_ESCAPE
                and state == "playing"
            ):
                state = "paused"

    # ---------------- GAME UPDATE ----------------

    if state == "playing":

        if move_timer >= move_delay:

            move_snake()
            move_timer = 0

    # ---------------- RENDER ----------------

    build_world()

    render_3d()

    render_hud()

    if state == "menu":

        render_menu()

    elif state == "paused":

        render_overlay(
            "PAUSED",
            "PRESS SPACE TO RESUME",
            PURPLE
        )

    elif state == "game_over":

        render_overlay(
            "GAME OVER",
            f"SCORE: {score}  |  PRESS ENTER",
            PINK
        )

    pygame.display.flip()


# =========================================================
# CLEANUP
# =========================================================

for texture, _, _ in text_cache.values():
    texture.release()

text_vao.release()
text_buffer.release()

vao.release()
vertex_buffer.release()

program.release()
text_program.release()

pygame.quit()
sys.exit()
