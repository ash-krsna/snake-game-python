
import turtle
import random
import time

# =====================================
# 1. SCREEN SETUP
# =====================================

screen = turtle.Screen()
screen.title("Python Snake Game")
screen.bgcolor("black")
screen.setup(width=600, height=600)
screen.tracer(0)

# =====================================
# 2. SNAKE HEAD
# =====================================

head = turtle.Turtle()
head.speed(0)
head.shape("square")
head.color("lime")
head.penup()
head.goto(0, 0)
head.direction = "stop"

# =====================================
# 3. FOOD
# =====================================

food = turtle.Turtle()
food.speed(0)
food.shape("circle")
food.color("red")
food.penup()
food.goto(0, 100)

# =====================================
# 4. SCORE
# =====================================

score = 0
high_score = 0

pen = turtle.Turtle()
pen.speed(0)
pen.color("white")
pen.penup()
pen.hideturtle()
pen.goto(0, 260)

segments = []


def update_score():
    pen.clear()
    pen.write(
        f"Score: {score}   High Score: {high_score}",
        align="center",
        font=("Arial", 18, "bold")
    )


# =====================================
# 5. SNAKE MOVEMENT FUNCTIONS
# =====================================

def go_up():
    if head.direction != "down":
        head.direction = "up"


def go_down():
    if head.direction != "up":
        head.direction = "down"


def go_left():
    if head.direction != "right":
        head.direction = "left"


def go_right():
    if head.direction != "left":
        head.direction = "right"


def move():
    if head.direction == "up":
        head.sety(head.ycor() + 20)

    elif head.direction == "down":
        head.sety(head.ycor() - 20)

    elif head.direction == "left":
        head.setx(head.xcor() - 20)

    elif head.direction == "right":
        head.setx(head.xcor() + 20)


# =====================================
# 6. FOOD GENERATION
# =====================================

def move_food():
    while True:
        x = random.randint(-13, 13) * 20
        y = random.randint(-13, 13) * 20

        # Food should not spawn inside the snake
        occupied = any(
            segment.distance(x, y) < 15
            for segment in segments
        )

        if not occupied and head.distance(x, y) >= 15:
            food.goto(x, y)
            break


# =====================================
# 7. RESET GAME
# =====================================

def reset_game():
    global score

    time.sleep(0.5)

    head.goto(0, 0)
    head.direction = "stop"

    for segment in segments:
        segment.hideturtle()

    segments.clear()

    score = 0
    update_score()
    move_food()


# =====================================
# 8. KEYBOARD CONTROLS
# =====================================

screen.listen()

screen.onkey(go_up, "Up")
screen.onkey(go_down, "Down")
screen.onkey(go_left, "Left")
screen.onkey(go_right, "Right")

# =====================================
# 9. INITIAL GAME SETTINGS
# =====================================

update_score()

# =====================================
# 10. MAIN GAME LOOP
# =====================================

while True:

    screen.update()

    # Save the previous head position
    old_x = head.xcor()
    old_y = head.ycor()

    # Move body segments
    for i in range(len(segments) - 1, 0, -1):
        x = segments[i - 1].xcor()
        y = segments[i - 1].ycor()

        segments[i].goto(x, y)

    # Move first body segment to old head position
    if len(segments) > 0:
        segments[0].goto(old_x, old_y)

    # Move snake head
    move()

    # =================================
    # 11. WALL COLLISION
    # =================================

    if (
        head.xcor() > 280 or
        head.xcor() < -280 or
        head.ycor() > 280 or
        head.ycor() < -280
    ):
        reset_game()

    # =================================
    # 12. FOOD COLLISION
    # =================================

    if head.distance(food) < 20:

        move_food()

        # Create new body segment
        new_segment = turtle.Turtle()
        new_segment.speed(0)
        new_segment.shape("square")
        new_segment.color("green")
        new_segment.penup()

        segments.append(new_segment)

        # Update score
        score += 10

        # Update high score
        if score > high_score:
            high_score = score

        update_score()

    # =================================
    # 13. SELF COLLISION
    # =================================

    for segment in segments:

        if segment.distance(head) < 10:
            reset_game()
            break

    # =================================
    # 14. GAME SPEED
    # =================================

    time.sleep(0.1)
