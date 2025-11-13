import pygame
import sys
import time
# PyOpenGL imports
from OpenGL.GL import *
from OpenGL.GLU import *

# --- 1. Pygame/OpenGL Initialization and Setup ---
pygame.init()

# Define colors (RGB 0-1 for OpenGL, but kept here for Pygame text rendering too)
WHITE = (1.0, 1.0, 1.0)
BLACK = (0.0, 0.0, 0.0)
RED = (1.0, 0.0, 0.0)    
GREEN = (0.0, 1.0, 0.0)
BLUE = (0.0, 0.0, 1.0)
YELLOW = (1.0, 1.0, 0.0)
PURPLE = (0.5, 0.0, 0.5) # Dark Purple 
ORANGE = (1.0, 0.65, 0.0) # Moving obstacle

# Game constants
TILE_SIZE = 40
TIME_LIMIT_SECONDS = 60
player_speed = 4 
MOVING_OBSTACLE_SPEED = 2 

# Font setup (Pygame fonts still needed for HUD/Menu text)
font_lg = pygame.font.Font(None, 74)
font_md = pygame.font.Font(None, 50)
font_sm = pygame.font.Font(None, 36)

# --- 2. Level Definitions ---
LEVEL_MAPS = {
    1: [ 
        "11111111111111111111", "1S000000000001000001", "11110111111001011101",
        "10000000001011000101", "10111111101011110101", "10000000001000000101",
        "11111111111111111101", "10000000000000000001", "10111111111111111111",
        "100000000000000000G1", "11111111111111111111"
    ],
    2: [ 
        "11111111111111111111", "1S010000001000100001", "11010111010110111011",
        "10000100000000001001", "10111111110111101111", "10000000000000010001",
        "11110111111110111101", "10000000000000000001", "10111111011111111111",
        "100000000000000000G1", "11111111111111111111"
    ],
    3: [ 
        "11111111111111111111", "1S000000000000000001", "11111111111111111101",
        "10000000000000000001", "10111111111111111111", "101000000000000000G1",
        "10111111111111111111", "10000000000000000001", "11111111111111111101",
        "10000000000000000001", "11111111111111111111"
    ]
}

# --- Coin Definition per Level ---
def get_initial_coins(level):
    def coin_rect(col, row):
        # Coins are still defined by Pygame Rects for collision
        return pygame.Rect(col * TILE_SIZE + TILE_SIZE // 2 - 5, row * TILE_SIZE + TILE_SIZE // 2 - 5, 10, 10)

    if level == 1:
        return [coin_rect(2, 1), coin_rect(15, 3), coin_rect(5, 5), coin_rect(1, 7)]
    elif level == 2:
        return [coin_rect(3, 1), coin_rect(15, 1), coin_rect(1, 3), coin_rect(5, 3), coin_rect(15, 5),
                coin_rect(1, 5), coin_rect(1, 7), coin_rect(15, 7), coin_rect(5, 9)]
    elif level == 3: 
          return [coin_rect(18, 1), coin_rect(1, 3), coin_rect(18, 3), coin_rect(18, 5), coin_rect(1, 9)]
    return []

# --- Moving Obstacle Variables for Level 3 ---
moving_obstacle_rect = pygame.Rect(2 * TILE_SIZE, 5 * TILE_SIZE + 10, TILE_SIZE * 2, TILE_SIZE // 2)
moving_obstacle_direction = 1 
MOVING_OBSTACLE_BOUND_LEFT = 2 * TILE_SIZE 
MOVING_OBSTACLE_BOUND_RIGHT = 17 * TILE_SIZE 

# --- Screen Setup ---
MAZE_ROWS = len(LEVEL_MAPS[1])
MAZE_COLS = len(LEVEL_MAPS[1][0])
SCREEN_WIDTH = MAZE_COLS * TILE_SIZE
SCREEN_HEIGHT = MAZE_ROWS * TILE_SIZE + 50 

# Initialize display with OPENGL flag
SCREEN = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.DOUBLEBUF | pygame.OPENGL)
pygame.display.set_caption("Maze Runner - OpenGL Hybrid")

# OpenGL Setup
def init_gl():
    """Initializes OpenGL context for 2D orthographic rendering."""
    # Convert 0-255 color black to 0.0-1.0
    glClearColor(0.0, 0.0, 0.0, 1.0) 
    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    # Set up orthographic projection: left, right, bottom, top
    # Note: SCREEN_HEIGHT, 0 makes (0,0) the top-left corner, matching Pygame
    gluOrtho2D(0, SCREEN_WIDTH, SCREEN_HEIGHT, 0) 
    glMatrixMode(GL_MODELVIEW)
    glLoadIdentity()

init_gl()

# Game state and variables
score = 0
level = 1
MAX_LEVEL = 3
game_state = "MENU"
start_time = 0
final_score = 0
coins = []
player_size = TILE_SIZE // 2 
player_rect = pygame.Rect(0, 0, player_size, player_size) 
goal_rect = pygame.Rect(0, 0, TILE_SIZE, TILE_SIZE)

# --- 3. OpenGL Drawing Helpers ---

def get_rgb_255(color):
    """
    Converts (R, G, B) float color (0.0-1.0) to (R, G, B) integer (0-255).
    Uses rounding and clamping for robustness.
    """
    # Fix: Ensure robust color conversion using rounding and clamping
    return tuple(min(255, max(0, int(round(c * 255)))) for c in color)

def draw_gl_rect(rect, color):
    """Draws a filled rectangle using OpenGL immediate mode (for game objects)."""
    glColor3fv(color)
    glBegin(GL_QUADS)
    glVertex2f(rect.left, rect.top)
    glVertex2f(rect.right, rect.top)
    glVertex2f(rect.right, rect.bottom)
    glVertex2f(rect.left, rect.bottom)
    glEnd()

def draw_gl_circle(center_x, center_y, radius, color):
    """Draws a simple circle using OpenGL immediate mode (for coins)."""
    glColor3fv(color)
    glBegin(GL_TRIANGLE_FAN)
    glVertex2f(center_x, center_y)
    num_segments = 30
    for i in range(num_segments + 1):
        angle = i * (2.0 * 3.14159 / num_segments)
        x = center_x + radius * pygame.math.cos(angle)
        y = center_y + radius * pygame.math.sin(angle)
        glVertex2f(x, y)
    glEnd()

# --- 4. Game Setup & Drawing Functions ---

def find_start_goal(maze):
    """Locates and returns the center coordinates for Start and Goal."""
    sx, sy, gx, gy = 0, 0, 0, 0
    for y, row in enumerate(maze):
        for x, char in enumerate(row):
            center_x = x * TILE_SIZE + TILE_SIZE // 2 - player_size // 2
            center_y = y * TILE_SIZE + TILE_SIZE // 2 - player_size // 2
            if char == 'S':
                sx, sy = center_x, center_y
            if char == 'G':
                gx = x * TILE_SIZE
                gy = y * TILE_SIZE
    return (sx, sy), (gx, gy)

def get_wall_rects(maze):
    """Generates and returns a list of Pygame Rects for wall tiles (for collision)."""
    wall_rects = []
    for y, row in enumerate(maze):
        for x, char in enumerate(row):
            if char == '1':
                wall_rects.append(pygame.Rect(x * TILE_SIZE, y * TILE_SIZE, TILE_SIZE, TILE_SIZE))
    return wall_rects

def draw_maze_gl(maze):
    """Draws the maze tiles (walls, goal) using OpenGL."""
    for y, row in enumerate(maze):
        for x, char in enumerate(row):
            rect = pygame.Rect(x * TILE_SIZE, y * TILE_SIZE, TILE_SIZE, TILE_SIZE)
            if char == '1':
                draw_gl_rect(rect, BLUE)
            elif char == 'G':
                goal_color = PURPLE if level == MAX_LEVEL else GREEN
                draw_gl_rect(rect, goal_color)

def draw_text(surface, text, font, color, x, y):
    """Renders text onto a Pygame surface (must use 0-255 RGB)."""
    # Uses the fixed conversion function
    color_255 = get_rgb_255(color)
    text_surface = font.render(text, True, color_255)
    text_rect = text_surface.get_rect(center=(x, y))
    surface.blit(text_surface, text_rect)

def draw_hud_background():
    """Draws the HUD background using Pygame (since it handles text)."""
    hud_y_offset = MAZE_ROWS * TILE_SIZE
    # Uses the fixed conversion function
    pygame.draw.rect(SCREEN, get_rgb_255((0.2, 0.2, 0.2)), (0, hud_y_offset, SCREEN_WIDTH, SCREEN_HEIGHT - hud_y_offset))


def reset_level(current_level, is_collision=False):
    """Loads the specified level map, sets player position, and resets coins/timer."""
    global score, start_time, coins, game_state, player_rect, goal_rect, level
    global moving_obstacle_direction, moving_obstacle_rect
    
    maze = LEVEL_MAPS.get(current_level, LEVEL_MAPS[1])
    (start_pos_x, start_pos_y), (goal_pos_x, goal_pos_y) = find_start_goal(maze)
    
    player_rect.topleft = (start_pos_x, start_pos_y)
    goal_rect.topleft = (goal_pos_x, goal_pos_y)
    level = current_level
    
    # Reset Moving Obstacle for Level 3
    moving_obstacle_rect.x = MOVING_OBSTACLE_BOUND_LEFT
    moving_obstacle_direction = 1
    
    # Apply Penalty
    if is_collision:
        score -= 5
        
    # Full Setup (on start or level change)
    if not is_collision:
        start_time = time.time()
        coins = get_initial_coins(current_level)

def draw_menu():
    SCREEN.fill(get_rgb_255(BLACK))
    draw_text(SCREEN, "MAZE RUNNER (OPENGL HYBRID)", font_lg, YELLOW, SCREEN_WIDTH // 2, 100)
    draw_text(SCREEN, "1. START GAME (LEVEL 1)", font_md, WHITE, SCREEN_WIDTH // 2, 250)
    draw_text(SCREEN, "2. INSTRUCTIONS", font_md, WHITE, SCREEN_WIDTH // 2, 350)
    draw_text(SCREEN, "3. QUIT", font_md, WHITE, SCREEN_WIDTH // 2, 450)

def draw_instructions():
    SCREEN.fill(get_rgb_255(BLACK))
    draw_text(SCREEN, "INSTRUCTIONS", font_lg, YELLOW, SCREEN_WIDTH // 2, 100)
    draw_text(SCREEN, "Controls: Use Arrow Keys to move.", font_sm, WHITE, SCREEN_WIDTH // 2, 200)
    draw_text(SCREEN, "Objective: Reach the Goal Tile.", font_sm, WHITE, SCREEN_WIDTH // 2, 250)
    draw_text(SCREEN, "Level 3: Beware of the MOVING ORANGE OBSTACLE!", font_sm, ORANGE, SCREEN_WIDTH // 2, 350)
    draw_text(SCREEN, "Press ESC to return to Menu.", font_sm, WHITE, SCREEN_WIDTH // 2, 450)

def draw_level_complete():
    SCREEN.fill(get_rgb_255(BLACK))
    draw_text(SCREEN, f"LEVEL {level} COMPLETE!", font_lg, GREEN, SCREEN_WIDTH // 2, 150)
    draw_text(SCREEN, f"Score: {score}", font_md, YELLOW, SCREEN_WIDTH // 2, 250)
    draw_text(SCREEN, "Press SPACE to proceed to the next stage!", font_sm, WHITE, SCREEN_WIDTH // 2, 400)

def draw_game_over(final_score):
    SCREEN.fill(get_rgb_255(BLACK))
    draw_text(SCREEN, "GAME OVER", font_lg, RED, SCREEN_WIDTH // 2, 150)
    draw_text(SCREEN, f"FINAL SCORE: {final_score}", font_md, YELLOW, SCREEN_WIDTH // 2, 250)
    draw_text(SCREEN, "Press 'P' to Play Again or 'Q' to Quit", font_sm, WHITE, SCREEN_WIDTH // 2, 400)


# --- 5. Main Game Loop ---
running = True
clock = pygame.time.Clock()

while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        
        # Explicitly handle system exit
        if event.type == pygame.KEYDOWN and event.key == pygame.K_q and game_state in ["MENU", "GAME_OVER"]:
            running = False
        
        # --- State Transition Logic ---
        if game_state == "MENU":
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_1: 
                    game_state = "PLAYING"
                    score = 0
                    reset_level(1, is_collision=False) 
                elif event.key == pygame.K_2: 
                    game_state = "INSTRUCTIONS"
                elif event.key == pygame.K_3:
                    running = False
        
        elif game_state == "INSTRUCTIONS":
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                game_state = "MENU"
                    
        elif game_state == "LEVEL_COMPLETE":
            if event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE:
                if level < MAX_LEVEL:
                    game_state = "PLAYING"
                    reset_level(level + 1, is_collision=False)
                else:
                    game_state = "GAME_OVER"
        
        elif game_state == "GAME_OVER":
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_p: 
                    score = 0
                    level = 1
                    game_state = "PLAYING"
                    reset_level(1, is_collision=False)

    # --- Game Logic (PLAYING state) ---
    if game_state == "PLAYING":
        
        # 5a. Player Movement and Wall Collision 
        keys = pygame.key.get_pressed()
        new_rect = player_rect.copy() 
        
        # Added explicit int() casting to ensure Pygame Rects remain integer-based
        if keys[pygame.K_LEFT]:
            new_rect.x = int(new_rect.x - player_speed)
        if keys[pygame.K_RIGHT]:
            new_rect.x = int(new_rect.x + player_speed)
        if keys[pygame.K_UP]:
            new_rect.y = int(new_rect.y - player_speed)
        if keys[pygame.K_DOWN]:
            new_rect.y = int(new_rect.y + player_speed)

        wall_rects = get_wall_rects(LEVEL_MAPS[level]) # Get walls for collision
        
        wall_hit = False
        for wall in wall_rects:
            if new_rect.colliderect(wall):
                wall_hit = True
                break
        
        # Check collision with moving obstacle ONLY in Level 3
        if level == 3 and new_rect.colliderect(moving_obstacle_rect):
            wall_hit = True
            
        if wall_hit:
            reset_level(level, is_collision=True)
        else:
            player_rect = new_rect

        # 5b. Moving Obstacle Logic 
        if level == 3:
            # Move the obstacle
            moving_obstacle_rect.x += MOVING_OBSTACLE_SPEED * moving_obstacle_direction
            
            # Reverse direction when hitting bounds
            if moving_obstacle_rect.right > MOVING_OBSTACLE_BOUND_RIGHT:
                moving_obstacle_direction = -1
            elif moving_obstacle_rect.left < MOVING_OBSTACLE_BOUND_LEFT:
                moving_obstacle_direction = 1

        # 5c. Coin Collection, Goal Check, Timer Check
        coins_to_remove = []
        for coin in coins:
            if player_rect.colliderect(coin):
                score += 10 
                coins_to_remove.append(coin)
        for coin in coins_to_remove:
            if coin in coins: coins.remove(coin)

        if player_rect.colliderect(goal_rect):
            score += 20 
            elapsed_time = time.time() - start_time
            if elapsed_time < TIME_LIMIT_SECONDS:
                score += int((TIME_LIMIT_SECONDS - elapsed_time) * 1)
            
            if level < MAX_LEVEL:
                game_state = "LEVEL_COMPLETE" 
            else:
                game_state = "GAME_OVER" 
                final_score = score
            
        elapsed_time = time.time() - start_time
        if elapsed_time > TIME_LIMIT_SECONDS:
            game_state = "GAME_OVER"
            final_score = score

    # --- 6. Drawing / Rendering (OpenGL commands first, then Pygame text overlay) ---
    
    # 6a. Clear Screen (OpenGL)
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
    glLoadIdentity() 
    
    # 6b. Draw Game Elements (OpenGL)
    if game_state == "PLAYING":
        
        draw_maze_gl(LEVEL_MAPS[level]) # Draw maze (walls, goal)

        if level == 3:
            draw_gl_rect(moving_obstacle_rect, ORANGE)
        
        for coin in coins:
            draw_gl_circle(coin.centerx, coin.centery, 5, YELLOW)

        draw_gl_rect(player_rect, RED)
        
    # 6c. Draw HUD/Menu Text (Pygame/CPU rendering for text)
    if game_state == "MENU":
        draw_menu()
    
    elif game_state == "INSTRUCTIONS":
        draw_instructions()

    elif game_state == "PLAYING":
        draw_hud_background() # Draw HUD background using Pygame
        
        time_left = max(0, TIME_LIMIT_SECONDS - int(time.time() - start_time))
        hud_y_offset = MAZE_ROWS * TILE_SIZE
        hud_y = hud_y_offset + 25 
        
        draw_text(SCREEN, f"Level: {level}/{MAX_LEVEL}", font_sm, WHITE, SCREEN_WIDTH - 100, hud_y)
        draw_text(SCREEN, f"Score: {score}", font_sm, WHITE, 100, hud_y)
        draw_text(SCREEN, f"Time: {time_left}", font_sm, WHITE, SCREEN_WIDTH // 2, hud_y)

    elif game_state == "LEVEL_COMPLETE":
        draw_level_complete()

    elif game_state == "GAME_OVER":
        draw_game_over(final_score)
            
    # Swap the OpenGL buffers (makes the new frame visible)
    pygame.display.flip() 
    clock.tick(60)

pygame.quit()
sys.exit()
