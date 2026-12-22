import ctypes
import json
import random
from pathlib import Path

import pygame


WIDTH = 600
HEIGHT = 440
PLAY_HEIGHT = 400
BLOCK_SIZE = 20
GAME_NAME = "Snake"
SAVE_FILE = Path(__file__).with_name("snake_high_score.json")

BLACK = (18, 18, 24)
PANEL = (28, 28, 38)
WHITE = (245, 245, 245)
GREEN = (0, 220, 100)
DARK_GREEN = (0, 150, 70)
RED = (230, 70, 70)
GOLD = (255, 205, 55)
BLUE = (85, 145, 255)
GRAY = (100, 100, 115)
DIFFICULTIES = ("慢速", "普通", "快速")
DIFFICULTY_SPEEDS = (8, 13, 18)
OBSTACLE_CHOICES = (0, 4, 8, 12, 16)


def set_keyboard_to_english():
    if not hasattr(ctypes, "windll"):
        return

    try:
        english_layout = ctypes.windll.user32.LoadKeyboardLayoutW(
            "00000409", 0x00000001
        )
        if english_layout:
            ctypes.windll.user32.ActivateKeyboardLayout(english_layout, 0)
    except (AttributeError, OSError):
        pass


def create_ui_font(size):
    for name in ("Microsoft JhengHei", "Microsoft YaHei", "MingLiU"):
        font_path = pygame.font.match_font(name)
        if font_path:
            return pygame.font.Font(font_path, size)
    return pygame.font.SysFont("arial", size)


def load_high_score():
    try:
        data = json.loads(SAVE_FILE.read_text(encoding="utf-8"))
        return max(0, int(data.get("high_score", 0)))
    except (OSError, json.JSONDecodeError, TypeError, ValueError):
        return 0


def save_high_score(score):
    try:
        SAVE_FILE.write_text(
            json.dumps({"high_score": score}, ensure_ascii=False),
            encoding="utf-8",
        )
    except OSError:
        pass


def spawn_free_position(snake, obstacles):
    free_cells = [
        (x, y)
        for x in range(0, WIDTH, BLOCK_SIZE)
        for y in range(0, PLAY_HEIGHT, BLOCK_SIZE)
        if (x, y) not in snake and (x, y) not in obstacles
    ]
    return random.choice(free_cells) if free_cells else None


def create_obstacles(snake, count=8):
    obstacles = set()
    for _ in range(count):
        position = spawn_free_position(snake, obstacles)
        if position is None:
            break
        obstacles.add(position)
    return obstacles


def direction_from_key(key, current_direction):
    directions = {
        pygame.K_UP: (0, -BLOCK_SIZE),
        pygame.K_w: (0, -BLOCK_SIZE),
        pygame.K_DOWN: (0, BLOCK_SIZE),
        pygame.K_s: (0, BLOCK_SIZE),
        pygame.K_LEFT: (-BLOCK_SIZE, 0),
        pygame.K_a: (-BLOCK_SIZE, 0),
        pygame.K_RIGHT: (BLOCK_SIZE, 0),
        pygame.K_d: (BLOCK_SIZE, 0),
    }
    requested = directions.get(key)
    if requested is None:
        return current_direction
    if (
        requested[0] == -current_direction[0]
        and requested[1] == -current_direction[1]
    ):
        return current_direction
    return requested


def adjust_setting(settings, option, change):
    if option == 0:
        settings["difficulty"] = (
            settings["difficulty"] + change
        ) % len(DIFFICULTIES)
    elif option == 1:
        current = OBSTACLE_CHOICES.index(settings["obstacles"])
        settings["obstacles"] = OBSTACLE_CHOICES[
            (current + change) % len(OBSTACLE_CHOICES)
        ]
        if settings["obstacles"] == 0:
            settings["wrap_walls"] = False
    elif option == 2:
        if settings["obstacles"] > 0:
            settings["wrap_walls"] = not settings["wrap_walls"]
        else:
            settings["wrap_walls"] = False
    elif option == 3:
        settings["bonus_food"] = not settings["bonus_food"]


def show_start_menu(screen, clock, font, title_font, settings):
    options = (
        "難度",
        "障礙物數量",
        "穿越牆壁",
        "金色獎勵食物",
    )
    selected = 0

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            if event.type in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN):
                mouse_x, mouse_y = event.pos
                for index in range(len(options)):
                    row_y = 175 + index * 44
                    if abs(mouse_y - row_y) <= 22:
                        selected = index
                        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                            adjust_setting(settings, index, 1 if mouse_x >= WIDTH // 2 else -1)
                if (
                    event.type == pygame.MOUSEBUTTONDOWN
                    and event.button == 1
                    and 355 <= mouse_y <= 391
                ):
                    return True
            if event.type != pygame.KEYDOWN:
                continue

            if event.key in (pygame.K_q, pygame.K_ESCAPE):
                return False
            if event.key in (pygame.K_UP, pygame.K_w):
                selected = (selected - 1) % len(options)
            elif event.key in (pygame.K_DOWN, pygame.K_s):
                selected = (selected + 1) % len(options)
            elif event.key in (pygame.K_LEFT, pygame.K_a):
                adjust_setting(settings, selected, -1)
            elif event.key in (pygame.K_RIGHT, pygame.K_d, pygame.K_SPACE):
                adjust_setting(settings, selected, 1)
            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                return True
        screen.fill(BLACK)
        title = title_font.render(GAME_NAME, True, GREEN)
        screen.blit(title, title.get_rect(center=(WIDTH // 2, 70)))
        subtitle = font.render("開始遊戲前調整設定", True, WHITE)
        screen.blit(subtitle, subtitle.get_rect(center=(WIDTH // 2, 115)))

        values = (
            DIFFICULTIES[settings["difficulty"]],
            str(settings["obstacles"]),
            "需有障礙物"
            if settings["obstacles"] == 0
            else "開啟"
            if settings["wrap_walls"]
            else "關閉",
            "開啟" if settings["bonus_food"] else "關閉",
        )
        for index, (label, value) in enumerate(zip(options, values)):
            color = (
                GRAY
                if index == 2 and settings["obstacles"] == 0
                else GOLD
                if index == selected
                else WHITE
            )
            row = font.render(f"{'▶' if index == selected else ' '} {label}: {value}", True, color)
            screen.blit(row, row.get_rect(center=(WIDTH // 2, 175 + index * 44)))

        start_button = pygame.Rect(WIDTH // 2 - 100, 355, 200, 36)
        pygame.draw.rect(screen, DARK_GREEN, start_button, border_radius=8)
        start_label = font.render("開始遊戲", True, WHITE)
        screen.blit(start_label, start_label.get_rect(center=start_button.center))
        instructions = font.render("方向鍵調整  滑鼠點選  Enter 開始  Esc 離開", True, BLUE)
        screen.blit(instructions, instructions.get_rect(center=(WIDTH // 2, 418)))
        pygame.display.flip()
        clock.tick(30)


def game_loop():
    pygame.init()
    set_keyboard_to_english()

    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption(GAME_NAME)
    clock = pygame.time.Clock()
    font = create_ui_font(22)
    title_font = create_ui_font(34)
    high_score = load_high_score()
    settings = {
        "difficulty": 1,
        "obstacles": 8,
        "wrap_walls": False,
        "bonus_food": True,
    }

    while True:
        if not show_start_menu(screen, clock, font, title_font, settings):
            pygame.quit()
            return

        snake = [(WIDTH // 2, PLAY_HEIGHT // 2)]
        direction = (BLOCK_SIZE, 0)
        obstacles = create_obstacles(snake, settings["obstacles"])
        food = spawn_free_position(snake, obstacles)
        golden_food = None
        golden_timer = 0
        score = 0
        eaten = 0
        paused = False
        game_over = False
        return_to_menu = False

        while not return_to_menu:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    set_keyboard_to_english()
                    pygame.quit()
                    return

                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_q:
                        set_keyboard_to_english()
                        pygame.quit()
                        return
                    if game_over:
                        if event.key == pygame.K_r:
                            set_keyboard_to_english()
                            return_to_menu = True
                        elif event.key == pygame.K_ESCAPE:
                            set_keyboard_to_english()
                            pygame.quit()
                            return
                        continue

                    if event.key == pygame.K_p:
                        paused = not paused
                    elif event.key == pygame.K_ESCAPE:
                        set_keyboard_to_english()
                        return_to_menu = True
                    elif not paused:
                        direction = direction_from_key(event.key, direction)

            if return_to_menu:
                if score > high_score:
                    high_score = score
                    save_high_score(high_score)
                break

            if not paused and not game_over:
                head_x, head_y = snake[0]
                new_head = (
                    head_x + direction[0],
                    head_y + direction[1],
                )

                hit_wall = (
                    new_head[0] < 0
                    or new_head[0] >= WIDTH
                    or new_head[1] < 0
                    or new_head[1] >= PLAY_HEIGHT
                )
                if settings["wrap_walls"]:
                    new_head = (new_head[0] % WIDTH, new_head[1] % PLAY_HEIGHT)
                    hit_wall = False
                hit_self = new_head in snake
                hit_obstacle = new_head in obstacles

                if hit_wall or hit_self or hit_obstacle:
                    game_over = True
                    set_keyboard_to_english()
                    if score > high_score:
                        high_score = score
                        save_high_score(high_score)
                else:
                    snake.insert(0, new_head)

                    if new_head == golden_food:
                        score += 50
                        eaten += 1
                        golden_food = None
                        golden_timer = 0
                    elif new_head == food:
                        score += 10
                        eaten += 1
                        food = spawn_free_position(snake, obstacles)
                    else:
                        snake.pop()

                    if (
                        settings["bonus_food"]
                        and eaten > 0
                        and eaten % 5 == 0
                        and golden_food is None
                    ):
                        golden_food = spawn_free_position(snake, obstacles)
                        golden_timer = 120

                    if golden_food is not None:
                        golden_timer -= 1
                        if golden_timer <= 0:
                            golden_food = None

            screen.fill(BLACK)
            pygame.draw.rect(screen, PANEL, (0, PLAY_HEIGHT, WIDTH, HEIGHT - PLAY_HEIGHT))

            for obstacle in obstacles:
                pygame.draw.rect(
                    screen,
                    GRAY,
                    (obstacle[0], obstacle[1], BLOCK_SIZE - 1, BLOCK_SIZE - 1),
                )

            if food is not None:
                pygame.draw.rect(
                    screen, RED, (food[0], food[1], BLOCK_SIZE - 1, BLOCK_SIZE - 1)
                )

            if golden_food is not None:
                pygame.draw.circle(
                    screen,
                    GOLD,
                    (
                        golden_food[0] + BLOCK_SIZE // 2,
                        golden_food[1] + BLOCK_SIZE // 2,
                    ),
                    BLOCK_SIZE // 2 - 1,
                )

            for index, segment in enumerate(snake):
                color = GREEN if index == 0 else DARK_GREEN
                pygame.draw.rect(
                    screen,
                    color,
                    (segment[0], segment[1], BLOCK_SIZE - 1, BLOCK_SIZE - 1),
                )

            level = min(10, 1 + score // 100)
            speed = min(24, DIFFICULTY_SPEEDS[settings["difficulty"]] + level - 1)
            hud = font.render(
                f"分數: {score}  最佳: {high_score}  等級: {level}",
                True,
                WHITE,
            )
            screen.blit(hud, (10, PLAY_HEIGHT + 9))

            controls = font.render("方向鍵/WASD 移動  P 暫停  Esc 設定  Q 離開", True, BLUE)
            screen.blit(controls, (10, PLAY_HEIGHT + 34))

            if paused:
                pause_text = title_font.render("暫停中", True, GOLD)
                text_rect = pause_text.get_rect(center=(WIDTH // 2, PLAY_HEIGHT // 2))
                screen.blit(pause_text, text_rect)

            if game_over:
                over_text = title_font.render("遊戲結束", True, RED)
                text_rect = over_text.get_rect(center=(WIDTH // 2, PLAY_HEIGHT // 2 - 20))
                screen.blit(over_text, text_rect)
                retry_text = font.render("按 R 回設定或按 Q 離開", True, WHITE)
                retry_rect = retry_text.get_rect(
                    center=(WIDTH // 2, PLAY_HEIGHT // 2 + 25)
                )
                screen.blit(retry_text, retry_rect)

            pygame.display.flip()
            clock.tick(speed)


if __name__ == "__main__":
    game_loop()
