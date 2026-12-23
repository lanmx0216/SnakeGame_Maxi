import ctypes
import json
import random
from pathlib import Path

import pygame

ADMIN_PASSCODE = "12345678"
WIDTH = 600
HEIGHT = 500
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
LIGHT_BLUE = (145, 215, 255)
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


def spawn_free_position(snake, obstacles, occupied=()):
    free_cells = [
        (x, y)
        for x in range(0, WIDTH, BLOCK_SIZE)
        for y in range(0, PLAY_HEIGHT, BLOCK_SIZE)
        if (x, y) not in snake and (x, y) not in obstacles and (x, y) not in occupied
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


def choose_bonus_food_interval(admin_settings):
    if admin_settings["bonus_spawn_mode"] == "random":
        return random.randint(
            admin_settings["bonus_range_min"],
            admin_settings["bonus_range_max"],
        )
    return admin_settings["bonus_every"]


def is_spawn_protected(spawn_started_at, has_eaten_food, now):
    return protection_seconds_remaining(
        spawn_started_at, has_eaten_food, now
    ) > 0


def protection_seconds_remaining(spawn_started_at, has_eaten_food, now):
    if has_eaten_food:
        return 0
    remaining_ms = max(0, 5000 - (now - spawn_started_at))
    return (remaining_ms + 999) // 1000


def request_admin_passcode(screen, clock, font):
    entered = ""
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 220))

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return None
            if event.type != pygame.KEYDOWN:
                continue
            if event.key == pygame.K_ESCAPE:
                return False
            if event.key == pygame.K_BACKSPACE:
                entered = entered[:-1]
            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                return entered == ADMIN_PASSCODE
            elif event.unicode.isdigit() and len(entered) < len(ADMIN_PASSCODE):
                entered += event.unicode

        screen.fill(BLACK)
        screen.blit(overlay, (0, 0))
        prompt = font.render("請輸入密碼", True, WHITE)
        screen.blit(prompt, prompt.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 25)))
        masked = font.render("*" * len(entered), True, GOLD)
        screen.blit(masked, masked.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 20)))
        pygame.display.flip()
        clock.tick(30)


def request_admin_number(screen, clock, font, label, current, minimum, maximum):
    entered = ""
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 220))

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return None
            if event.type != pygame.KEYDOWN:
                continue
            if event.key == pygame.K_ESCAPE:
                return None
            if event.key == pygame.K_BACKSPACE:
                entered = entered[:-1]
            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                if entered:
                    value = int(entered)
                    return value if minimum <= value <= maximum else None
                return current
            elif event.unicode.isdigit() and len(entered) < 9:
                entered += event.unicode

        screen.fill(BLACK)
        screen.blit(overlay, (0, 0))
        prompt = font.render(
            f"{label}（{minimum}–{maximum}）輸入數值後按 Enter",
            True,
            WHITE,
        )
        screen.blit(prompt, prompt.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 25)))
        value_text = font.render(entered or str(current), True, GOLD)
        screen.blit(value_text, value_text.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 20)))
        pygame.display.flip()
        clock.tick(30)


_admin_m_pressed_at = None


def is_admin_combo(event):
    global _admin_m_pressed_at

    if event.type != pygame.KEYDOWN:
        return False

    if event.key == pygame.K_m:
        _admin_m_pressed_at = pygame.time.get_ticks()
        return False

    if event.key == pygame.K_x:
        now = pygame.time.get_ticks()
        triggered = (
            _admin_m_pressed_at is not None
            and 0 <= now - _admin_m_pressed_at <= 200
        )
        _admin_m_pressed_at = None
        return triggered

    _admin_m_pressed_at = None
    return False


def show_admin_menu(
    screen, clock, font, title_font, admin_settings, settings, game_state
):
    options = [
        "無敵模式",
        "反向操作",
        "FPS（0=自動）",
        "得分倍率",
        "起始分數",
        "金色食物間隔模式",
        "固定間隔（普通食物數）",
        "隨機間隔下限",
        "隨機間隔上限",
        "下局開始送金色食物",
    ]
    if game_state is not None:
        options.extend(("修改本局分數", "立即生成金色食物"))
    selected = 0

    def set_numeric(index, value):
        if index == 2:
            admin_settings["fps"] = value or None
        elif index == 3:
            admin_settings["score_multiplier"] = value
        elif index == 4:
            settings["starting_score"] = value
        elif index == 6:
            admin_settings["bonus_every"] = value
        elif index == 7:
            admin_settings["bonus_range_min"] = value
            admin_settings["bonus_range_max"] = max(
                value, admin_settings["bonus_range_max"]
            )
        elif index == 8:
            admin_settings["bonus_range_max"] = value
            admin_settings["bonus_range_min"] = min(
                value, admin_settings["bonus_range_min"]
            )
        elif index == 10 and game_state is not None:
            game_state["score"] = value

    def edit_numeric(index):
        fields = {
            2: ("FPS（0=自動）", admin_settings["fps"] or 0, 0, 120),
            3: ("得分倍率", admin_settings["score_multiplier"], 1, 100),
            4: ("起始分數", settings["starting_score"], 0, 999999999),
            6: ("固定間隔", admin_settings["bonus_every"], 1, 100),
            7: ("隨機間隔下限", admin_settings["bonus_range_min"], 1, 100),
            8: ("隨機間隔上限", admin_settings["bonus_range_max"], 1, 100),
        }
        if index == 10 and game_state is not None:
            fields[index] = ("本局分數", game_state["score"], 0, 999999999)
        if index in fields:
            label, current, minimum, maximum = fields[index]
            value = request_admin_number(
                screen, clock, font, label, current, minimum, maximum
            )
            if value is not None:
                set_numeric(index, value)

    def adjust(index, change):
        if index == 0:
            admin_settings["invincible"] = not admin_settings["invincible"]
        elif index == 1:
            admin_settings["reverse_controls"] = not admin_settings["reverse_controls"]
        elif index == 2:
            current_fps = admin_settings["fps"] or 0
            set_numeric(index, max(0, min(120, current_fps + change)))
        elif index == 3:
            set_numeric(
                index,
                max(1, min(100, admin_settings["score_multiplier"] + change)),
            )
        elif index == 4:
            set_numeric(
                index, max(0, settings["starting_score"] + change * 10)
            )
        elif index == 5:
            admin_settings["bonus_spawn_mode"] = (
                "random"
                if admin_settings["bonus_spawn_mode"] == "fixed"
                else "fixed"
            )
        elif index == 6:
            set_numeric(index, max(1, min(100, admin_settings["bonus_every"] + change)))
        elif index == 7:
            set_numeric(
                index,
                max(1, min(100, admin_settings["bonus_range_min"] + change)),
            )
        elif index == 8:
            set_numeric(
                index,
                max(1, min(100, admin_settings["bonus_range_max"] + change)),
            )
        elif index == 9:
            admin_settings["bonus_at_start"] = not admin_settings["bonus_at_start"]
        elif index == 10 and game_state is not None:
            set_numeric(index, max(0, game_state["score"] + change * 10))
        elif index == 11 and game_state is not None:
            return "spawn_bonus"
        return None

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return "quit"
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return None
                if event.key in (pygame.K_UP, pygame.K_w):
                    selected = (selected - 1) % len(options)
                elif event.key in (pygame.K_DOWN, pygame.K_s):
                    selected = (selected + 1) % len(options)
                elif event.key in (pygame.K_LEFT, pygame.K_a):
                    action = adjust(selected, -1)
                    if action:
                        return action
                elif event.key in (pygame.K_RIGHT, pygame.K_d, pygame.K_SPACE):
                    action = adjust(selected, 1)
                    if action:
                        return action
                elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                    if selected in (2, 3, 4, 6, 7, 8, 10):
                        edit_numeric(selected)
                    else:
                        action = adjust(selected, 1)
                        if action:
                            return action
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                for index in range(len(options)):
                    row_y = 80 + index * 34
                    if abs(event.pos[1] - row_y) <= 20:
                        selected = index
                        action = adjust(index, 1 if event.pos[0] >= WIDTH // 2 else -1)
                        if action:
                            return action

        screen.fill((10, 10, 18))
        title = title_font.render(GAME_NAME, True, GOLD)
        screen.blit(title, title.get_rect(center=(WIDTH // 2, 32)))
        fps_label = "自動" if admin_settings["fps"] is None else str(admin_settings["fps"])
        values = [
            "開啟" if admin_settings["invincible"] else "關閉",
            "開啟" if admin_settings["reverse_controls"] else "關閉",
            f"{fps_label} FPS",
            f"{admin_settings['score_multiplier']} 倍",
            str(settings["starting_score"]),
            "隨機" if admin_settings["bonus_spawn_mode"] == "random" else "固定",
            str(admin_settings["bonus_every"]),
            str(admin_settings["bonus_range_min"]),
            str(admin_settings["bonus_range_max"]),
            "開啟" if admin_settings["bonus_at_start"] else "關閉",
        ]
        if game_state is not None:
            values.extend((str(game_state["score"]), "執行"))
        for index, (label, value) in enumerate(zip(options, values)):
            color = GOLD if index == selected else WHITE
            row = font.render(
                f"{'▶' if index == selected else ' '} {label}: {value}",
                True,
                color,
            )
            screen.blit(row, row.get_rect(center=(WIDTH // 2, 80 + index * 34)))
        instructions = font.render(
            "↑↓ 選擇  ←→ 微調  Enter 輸入數值/切換  Esc 返回",
            True,
            BLUE,
        )
        screen.blit(instructions, instructions.get_rect(center=(WIDTH // 2, HEIGHT - 18)))
        pygame.display.flip()
        clock.tick(30)


def direction_from_key(key, current_direction, reverse=False):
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
    if reverse:
        requested = (-requested[0], -requested[1])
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


def show_start_menu(screen, clock, font, title_font, settings, admin_settings):
    base_options = (
        "難度",
        "障礙物數量",
        "穿越牆壁",
        "金色獎勵食物",
    )
    selected = 0

    while True:
        options = base_options
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            if is_admin_combo(event):
                authenticated = request_admin_passcode(screen, clock, font)
                if authenticated is None:
                    return False
                if authenticated:
                    result = show_admin_menu(
                        screen,
                        clock,
                        font,
                        title_font,
                        admin_settings,
                        settings,
                        game_state=None,
                    )
                    if result == "quit":
                        return False
                continue
            if event.type in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN):
                mouse_x, mouse_y = event.pos
                for index in range(len(options)):
                    row_y = 150 + index * 40
                    if abs(mouse_y - row_y) <= 20:
                        selected = index
                        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                            adjust_setting(
                                settings, index, 1 if mouse_x >= WIDTH // 2 else -1
                            )
                if (
                    event.type == pygame.MOUSEBUTTONDOWN
                    and event.button == 1
                    and 350 <= mouse_y <= 391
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
        screen.blit(title, title.get_rect(center=(WIDTH // 2, 52)))
        subtitle = font.render("開始遊戲前調整設定", True, WHITE)
        screen.blit(subtitle, subtitle.get_rect(center=(WIDTH // 2, 88)))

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
            screen.blit(row, row.get_rect(center=(WIDTH // 2, 150 + index * 40)))

        start_button = pygame.Rect(WIDTH // 2 - 100, 350, 200, 40)
        pygame.draw.rect(screen, DARK_GREEN, start_button, border_radius=8)
        start_label = font.render("開始遊戲", True, WHITE)
        screen.blit(start_label, start_label.get_rect(center=start_button.center))
        instructions = font.render(
            "方向鍵/滑鼠調整  Enter 開始  Esc 離開",
            True,
            BLUE,
        )
        screen.blit(instructions, instructions.get_rect(center=(WIDTH // 2, 420)))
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
        "starting_score": 0,
    }
    admin_settings = {
        "invincible": False,
        "reverse_controls": False,
        "fps": None,
        "score_multiplier": 1,
        "bonus_at_start": False,
        "bonus_spawn_mode": "fixed",
        "bonus_every": 3,
        "bonus_range_min": 2,
        "bonus_range_max": 5,
    }

    while True:
        started = show_start_menu(
            screen,
            clock,
            font,
            title_font,
            settings,
            admin_settings,
        )
        if not started:
            pygame.quit()
            return

        snake = [(WIDTH // 2, PLAY_HEIGHT // 2)]
        direction = (BLOCK_SIZE, 0)
        obstacles = create_obstacles(snake, settings["obstacles"])
        food = spawn_free_position(snake, obstacles)
        golden_food = None
        score = settings["starting_score"]
        eaten = 0
        next_bonus_at = choose_bonus_food_interval(admin_settings)
        golden_time_left = 0
        spawn_started_at = pygame.time.get_ticks()
        has_eaten_food = False
        if admin_settings["bonus_at_start"]:
            golden_food = spawn_free_position(
                snake, obstacles, occupied=(food,)
            )
            golden_time_left = 10000 if golden_food is not None else 0
        paused = False
        game_over = False
        return_to_menu = False

        while not return_to_menu:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    set_keyboard_to_english()
                    pygame.quit()
                    return
                if is_admin_combo(event):
                    authenticated = request_admin_passcode(screen, clock, font)
                    if authenticated is None:
                        set_keyboard_to_english()
                        pygame.quit()
                        return
                    if authenticated:
                        game_state = {
                            "score": score,
                            "eaten": eaten,
                            "next_bonus_at": next_bonus_at,
                        }
                        old_bonus_config = (
                            admin_settings["bonus_spawn_mode"],
                            admin_settings["bonus_every"],
                            admin_settings["bonus_range_min"],
                            admin_settings["bonus_range_max"],
                        )
                        action = show_admin_menu(
                            screen,
                            clock,
                            font,
                            title_font,
                            admin_settings,
                            settings,
                            game_state,
                        )
                        score = game_state["score"]
                        if action == "quit":
                            set_keyboard_to_english()
                            pygame.quit()
                            return
                        if action == "spawn_bonus":
                            golden_food = spawn_free_position(
                                snake, obstacles, occupied=(food,)
                            )
                            golden_time_left = 10000 if golden_food is not None else 0
                        new_bonus_config = (
                            admin_settings["bonus_spawn_mode"],
                            admin_settings["bonus_every"],
                            admin_settings["bonus_range_min"],
                            admin_settings["bonus_range_max"],
                        )
                        if new_bonus_config != old_bonus_config:
                            next_bonus_at = eaten + choose_bonus_food_interval(
                                admin_settings
                            )
                        spawn_started_at = pygame.time.get_ticks()
                        has_eaten_food = False
                        if score > high_score:
                            high_score = score
                            save_high_score(high_score)
                    continue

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
                        was_paused = paused
                        paused = not paused
                        if was_paused and not paused:
                            spawn_started_at = pygame.time.get_ticks()
                            has_eaten_food = False
                    elif event.key == pygame.K_ESCAPE:
                        set_keyboard_to_english()
                        return_to_menu = True
                    elif not paused:
                        direction = direction_from_key(
                            event.key,
                            direction,
                            admin_settings["reverse_controls"],
                        )

            if return_to_menu:
                if score > high_score:
                    high_score = score
                    save_high_score(high_score)
                break

            protection_countdown = protection_seconds_remaining(
                spawn_started_at, has_eaten_food, pygame.time.get_ticks()
            )
            spawn_protection = protection_countdown > 0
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
                if (
                    settings["wrap_walls"]
                    or admin_settings["invincible"]
                    or spawn_protection
                ):
                    new_head = (new_head[0] % WIDTH, new_head[1] % PLAY_HEIGHT)
                    hit_wall = False
                hit_self = new_head in snake
                hit_obstacle = new_head in obstacles

                if (
                    hit_wall or hit_self or hit_obstacle
                ) and not admin_settings["invincible"] and not spawn_protection:
                    game_over = True
                    set_keyboard_to_english()
                    if score > high_score:
                        high_score = score
                        save_high_score(high_score)
                else:
                    snake.insert(0, new_head)

                    if new_head == golden_food:
                        score += 50 * admin_settings["score_multiplier"]
                        has_eaten_food = True
                        golden_food = None
                        golden_time_left = 0
                    elif new_head == food:
                        score += 10 * admin_settings["score_multiplier"]
                        eaten += 1
                        has_eaten_food = True
                        food = spawn_free_position(snake, obstacles)
                    else:
                        snake.pop()

                    if (
                        settings["bonus_food"]
                        and eaten >= next_bonus_at
                        and golden_food is None
                    ):
                        golden_food = spawn_free_position(
                            snake, obstacles, occupied=(food,)
                        )
                        next_bonus_at = eaten + choose_bonus_food_interval(
                            admin_settings
                        )
                        golden_time_left = 10000

                    if golden_food is not None and clock.get_time() > 0:
                        golden_time_left -= clock.get_time()
                        if golden_time_left <= 0:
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
                pulse = (pygame.time.get_ticks() // 250) % 2
                center = (
                    golden_food[0] + BLOCK_SIZE // 2,
                    golden_food[1] + BLOCK_SIZE // 2,
                )
                pygame.draw.circle(screen, GOLD, center, BLOCK_SIZE // 2 + pulse * 2)
                pygame.draw.circle(
                    screen, (255, 255, 220), center,
                    BLOCK_SIZE // 2 - 1,
                )

            for index, segment in enumerate(snake):
                color = GREEN if index == 0 else DARK_GREEN
                pygame.draw.rect(
                    screen,
                    color,
                    (segment[0], segment[1], BLOCK_SIZE - 1, BLOCK_SIZE - 1),
                )
                if spawn_protection:
                    pygame.draw.rect(
                        screen,
                        LIGHT_BLUE,
                        (
                            segment[0] - 2,
                            segment[1] - 2,
                            BLOCK_SIZE + 3,
                            BLOCK_SIZE + 3,
                        ),
                        width=2,
                    )
            if spawn_protection:
                countdown = title_font.render(
                    str(protection_countdown),
                    True,
                    LIGHT_BLUE,
                )
                head_x, head_y = snake[0]
                countdown_rect = countdown.get_rect(
                    center=(head_x + BLOCK_SIZE // 2, max(18, head_y - 20))
                )
                screen.blit(countdown, countdown_rect)

            level = min(10, 1 + score // 100)
            speed = min(24, DIFFICULTY_SPEEDS[settings["difficulty"]] + level - 1)
            fps = admin_settings["fps"] or speed
            hud = font.render(
                f"分數: {score}  最佳: {high_score}  等級: {level}"
                f"  FPS: {fps}",
                True,
                WHITE,
            )
            screen.blit(hud, (10, PLAY_HEIGHT + 9))
            if (
                admin_settings["invincible"]
                or admin_settings["reverse_controls"]
                or admin_settings["fps"] is not None
                or admin_settings["score_multiplier"] > 1
            ):
                admin_status = font.render(
                    f"無敵:{'開' if admin_settings['invincible'] else '關'}"
                    f"  反向:{'開' if admin_settings['reverse_controls'] else '關'}"
                    f"  倍率:{admin_settings['score_multiplier']}x",
                    True,
                    GOLD,
                )
                screen.blit(admin_status, (300, PLAY_HEIGHT + 9))
            controls = font.render(
                "方向鍵/WASD 移動  P 暫停  Esc 設定",
                True,
                BLUE,
            )
            screen.blit(controls, (10, PLAY_HEIGHT + 34))
            if settings["bonus_food"] or golden_food is not None:
                if golden_food is None:
                    bonus_status = "金色食物：等待生成"
                else:
                    seconds_left = max(1, (golden_time_left + 999) // 1000)
                    bonus_status = f"金色食物出現了！吃到 +50 分，剩 {seconds_left} 秒"
                bonus_text = font.render(bonus_status, True, GOLD)
                screen.blit(bonus_text, (10, PLAY_HEIGHT + 58))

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
            clock.tick(fps)


if __name__ == "__main__":
    game_loop()
