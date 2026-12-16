import pygame
import random

# 初始化 Pygame
pygame.init()

# 視窗與網格設定
WIDTH, HEIGHT = 600, 400
BLOCK_SIZE = 20
FPS = 10  # 遊戲速度（數字越大蛇跑越快）

# 顏色設定 (R, G, B)
BLACK = (20, 20, 20)
WHITE = (255, 255, 255)
GREEN = (0, 220, 100)
DARK_GREEN = (0, 160, 70)
RED = (230, 60, 60)

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Pygame 貪吃蛇")
clock = pygame.time.Clock()
font = pygame.font.SysFont("arial", 24)


def spawn_food(snake):
    """隨機生成食物，確保不會出現在蛇的身體上"""
    while True:
        x = random.randrange(0, WIDTH, BLOCK_SIZE)
        y = random.randrange(0, HEIGHT, BLOCK_SIZE)
        if (x, y) not in snake:
            return (x, y)


def game_loop():
    # 蛇的初始位置與身體座標串列（第一格為蛇頭）
    snake = [(WIDTH // 2, HEIGHT // 2)]
    direction = (BLOCK_SIZE, 0)  # 初始向右移動
    food = spawn_food(snake)
    score = 0
    game_over = False

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                return

            if event.type == pygame.KEYDOWN:
                if game_over:
                    if event.key == pygame.K_r:
                        game_loop()  # 按 R 重新開始
                        return
                    elif event.key == pygame.K_q:
                        pygame.quit()
                        return
                else:
                    # 方向控制（防止直接 180 度迴轉撞到自己）
                    if event.key == pygame.K_UP and direction != (0, BLOCK_SIZE):
                        direction = (0, -BLOCK_SIZE)
                    elif event.key == pygame.K_DOWN and direction != (0, -BLOCK_SIZE):
                        direction = (0, BLOCK_SIZE)
                    elif event.key == pygame.K_LEFT and direction != (BLOCK_SIZE, 0):
                        direction = (-BLOCK_SIZE, 0)
                    elif event.key == pygame.K_RIGHT and direction != (-BLOCK_SIZE, 0):
                        direction = (BLOCK_SIZE, 0)

        if not game_over:
            # 計算新的蛇頭座標
            head_x, head_y = snake[0]
            new_head = (head_x + direction[0], head_y + direction[1])

            # 檢查是否撞牆或撞到身體
            if (
                new_head[0] < 0
                or new_head[0] >= WIDTH
                or new_head[1] < 0
                or new_head[1] >= HEIGHT
                or new_head in snake
            ):
                game_over = True
            else:
                snake.insert(0, new_head)  # 加入新蛇頭

                # 檢查是否吃到食物
                if new_head == food:
                    score += 10
                    food = spawn_food(snake)
                else:
                    snake.pop()  # 沒吃到食物則移除尾巴，維持長度

        # 繪製畫面
        screen.fill(BLACK)

        # 畫食物
        pygame.draw.rect(screen, RED, (food[0], food[1], BLOCK_SIZE, BLOCK_SIZE))

        # 畫蛇（蛇頭與身體用不同深淺的綠色區分）
        for index, segment in enumerate(snake):
            color = GREEN if index == 0 else DARK_GREEN
            pygame.draw.rect(
                screen, color, (segment[0], segment[1], BLOCK_SIZE - 1, BLOCK_SIZE - 1)
            )

        # 顯示分數
        score_text = font.render(f"Score: {score}", True, WHITE)
        screen.blit(score_text, (10, 10))

        # Game Over 提示
        if game_over:
            over_text = font.render(
                "Game Over! Press R to Restart or Q to Quit", True, RED
            )
            text_rect = over_text.get_rect(center=(WIDTH // 2, HEIGHT // 2))
            screen.blit(over_text, text_rect)

        
        FPS = 10+score*0.1 #add speed by the score
        
        pygame.display.flip()
        clock.tick(FPS)


if __name__ == "__main__":
    game_loop()
