import pygame
import sys
import time

# --- 1. Pygame Initialization and Setup ---
pygame.init()

# Define screen dimensions
TILE_SIZE = 40 # Standardized tile size for the grid
# Calculate screen size based on the maze map size
MAZE_L1 = [
    "11111111111111111111",
    "1S000000000001000001",
    "11110111111001011101",
    "10000000001011000101",
    "10111111101011110101",
    "10000000001000000101",
    "11111111111111111101",
    "10000000000000000001",
    "10111111111111111111",
    "100000000000000000G1",
    "11111111111111111111"
]
MAZE_ROWS = len(MAZE_L1)
MAZE_COLS = len(MAZE_L1[0])

SCREEN_WIDTH = MAZE_COLS * TILE_SIZE
SCREEN_HEIGHT = MAZE_ROWS * TILE_SIZE + 50 # Add space for HUD

SCREEN = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption("Maze Runner - Debugged")

# Define colors
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
RED = (255, 0, 0)
GREEN = (0, 255, 0)
BLUE = (0, 0, 255)
YELLOW = (255, 255, 0)

# Game state and variables
score = 0
level = 1
player_speed = 4 # Reduced speed for better control
game_state = "MENU"
TIME_LIMIT_SECONDS = 60
start_time = 0
final_score = 0 # Variable to hold the final score

# Font setup
font_lg = pygame.font.Font(None, 74)
font_md = pygame.font.Font(None, 50)
font_sm = pygame.font.Font(None, 36)

# Player setup
player_size = TILE_SIZE // 2 
player_rect = pygame.Rect(0, 0, player_size, player_size) 

# --- 2. Game Elements: Player, Maze, Coins ---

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
                # The goal is drawn as a full tile, so the player needs to touch the tile.
                gx = x * TILE_SIZE
                gy = y * TILE_SIZE
    return (sx, sy), (gx, gy)

(start_pos_x, start_pos_y), (goal_pos_x, goal_pos_y) = find_start_goal(MAZE_L1)
goal_rect = pygame.Rect(goal_pos_x, goal_pos_y, TILE_SIZE, TILE_SIZE)

# Coin positions (positioned in the center of their respective tiles)
def get_initial_coins():
    return [
        pygame.Rect(2 * TILE_SIZE + TILE_SIZE // 2 - 5, 1 * TILE_SIZE + TILE_SIZE // 2 - 5, 10, 10),
        pygame.Rect(15 * TILE_SIZE + TILE_SIZE // 2 - 5, 3 * TILE_SIZE + TILE_SIZE // 2 - 5, 10, 10),
        pygame.Rect(5 * TILE_SIZE + TILE_SIZE // 2 - 5, 5 * TILE_SIZE + TILE_SIZE // 2 - 5, 10, 10),
    ]
coins = [] # Initialize empty list

# --- 3. Core Game Functions ---

def draw_text(surface, text, font, color, x, y):
    """Utility function to draw text."""
    text_surface = font.render(text, True, color)
    text_rect = text_surface.get_rect(center=(x, y))
    surface.blit(text_surface, text_rect)

def draw_maze(surface, maze):
    """Draws the maze walls and returns a list of wall rectangles."""
    wall_rects = []
    # Draw maze tiles
    for y, row in enumerate(maze):
        for x, char in enumerate(row):
            rect = pygame.Rect(x * TILE_SIZE, y * TILE_SIZE, TILE_SIZE, TILE_SIZE)
            if char == '1': # Wall
                pygame.draw.rect(surface, BLUE, rect)
                wall_rects.append(rect)
            elif char == 'G': # Goal
                pygame.draw.rect(surface, GREEN, rect)
                
    # Draw HUD background below the maze
    hud_rect = pygame.Rect(0, MAZE_ROWS * TILE_SIZE, SCREEN_WIDTH, SCREEN_HEIGHT - MAZE_ROWS * TILE_SIZE)
    pygame.draw.rect(surface, (50, 50, 50), hud_rect) # Dark gray background
    
    return wall_rects

def reset_level(is_collision=False):
    """Resets player position and initializes game variables for the stage."""
    global score, start_time, coins, game_state
    
    # Apply wall penalty if reset was triggered by collision
    if is_collision:
        score -= 5
        
    # Reset position to start tile, centered
    player_rect.topleft = (start_pos_x, start_pos_y)
    
    # Only reset timer and coins if it's a fresh start or full level retry
    if not is_collision:
        start_time = time.time()
        coins = get_initial_coins() # Reload coins for the stage

# --- 4. Menu and Instructions Screens (Simplified) ---

def draw_menu():
    """Displays the main menu."""
    SCREEN.fill(BLACK)
    draw_text(SCREEN, "MAZE RUNNER", font_lg, YELLOW, SCREEN_WIDTH // 2, 100)
    
    # Options 
    draw_text(SCREEN, "1. START GAME", font_md, WHITE, SCREEN_WIDTH // 2, 250)
    draw_text(SCREEN, "2. INSTRUCTIONS", font_md, WHITE, SCREEN_WIDTH // 2, 350)
    draw_text(SCREEN, "3. QUIT", font_md, WHITE, SCREEN_WIDTH // 2, 450)

def draw_instructions():
    """Displays game instructions."""
    # ... (same as original, for brevity)
    SCREEN.fill(BLACK)
    draw_text(SCREEN, "INSTRUCTIONS", font_lg, YELLOW, SCREEN_WIDTH // 2, 100)
    draw_text(SCREEN, "Controls: Use Arrow Keys to move.", font_sm, WHITE, SCREEN_WIDTH // 2, 200)
    draw_text(SCREEN, "Objective: Reach the Green Goal.", font_sm, WHITE, SCREEN_WIDTH // 2, 250)
    draw_text(SCREEN, "Coins: +10 Points.", font_sm, WHITE, SCREEN_WIDTH // 2, 300)
    draw_text(SCREEN, "Walls: -5 Points and Restart to Start.", font_sm, RED, SCREEN_WIDTH // 2, 350)
    draw_text(SCREEN, "Press ESC to return to Menu.", font_sm, WHITE, SCREEN_WIDTH // 2, 450)

def draw_game_over(final_score):
    """Displays the game over screen."""
    SCREEN.fill(BLACK)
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
        
        # General Key Handling for State Transitions
        if game_state == "MENU":
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_1: # Start Game
                    game_state = "PLAYING"
                    score = 0 # Ensure score is 0 at start
                    reset_level(is_collision=False) # Full initial setup
                elif event.key == pygame.K_2: # Instructions
                    game_state = "INSTRUCTIONS"
                elif event.key == pygame.K_3 or event.key == pygame.K_q: # Quit
                    running = False
        
        elif game_state == "INSTRUCTIONS":
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    game_state = "MENU"
                    
        elif game_state == "GAME_OVER":
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_p: # Play Again
                    score = 0
                    level = 1
                    game_state = "PLAYING"
                    reset_level(is_collision=False)
                elif event.key == pygame.K_q: # Quit
                    running = False

    # --- Game Logic (Only runs in PLAYING state) ---
    if game_state == "PLAYING":
        
        # 5a. Player Movement and Collision Check
        keys = pygame.key.get_pressed()
        
        new_rect = player_rect.copy() # Use a temporary rect for prediction
        
        # Apply movements to the temporary rect
        if keys[pygame.K_LEFT]:
            new_rect.x -= player_speed
        if keys[pygame.K_RIGHT]:
            new_rect.x += player_speed
        if keys[pygame.K_UP]:
            new_rect.y -= player_speed
        if keys[pygame.K_DOWN]:
            new_rect.y += player_speed

        # Get wall rects from drawing (this is inefficient but works for a small maze)
        wall_rects = draw_maze(SCREEN, MAZE_L1) 
        
        wall_hit = False
        # Check collision with walls using the predicted position (new_rect)
        for wall in wall_rects:
            if new_rect.colliderect(wall):
                wall_hit = True
                break

        if wall_hit:
            # Wall Collision: Reset position and deduct points
            reset_level(is_collision=True)
        else:
            # No collision: Apply movement
            player_rect = new_rect

        # 5b. Coin Collection
        coins_to_remove = []
        for coin in coins:
            if player_rect.colliderect(coin):
                score += 10 
                coins_to_remove.append(coin)
        
        # Remove collected coins
        for coin in coins_to_remove:
            if coin in coins:
                coins.remove(coin)

        # 5c. Goal Check and Stage Progression
        if player_rect.colliderect(goal_rect):
            score += 20 # Complete stage +20 points
            
            # Bonus points calculation
            elapsed_time = time.time() - start_time
            time_left = max(0, TIME_LIMIT_SECONDS - elapsed_time)
            bonus_points = 0
            if elapsed_time < TIME_LIMIT_SECONDS / 2:
                bonus_points = 50 # Example bonus
                score += bonus_points
                
            game_state = "GAME_OVER" 
            final_score = score
            
        # 5d. Timer Check
        elapsed_time = time.time() - start_time
        if elapsed_time > TIME_LIMIT_SECONDS:
            game_state = "GAME_OVER"
            final_score = score

    # --- 6. Drawing / Rendering ---
    SCREEN.fill(BLACK)

    if game_state == "MENU":
        draw_menu()
    
    elif game_state == "INSTRUCTIONS":
        draw_instructions()

    elif game_state == "PLAYING":
        
        # Draw game elements
        wall_rects = draw_maze(SCREEN, MAZE_L1) # This also draws the Goal
        
        # Draw Coins (as yellow circles)
        for coin in coins:
            pygame.draw.circle(SCREEN, YELLOW, coin.center, 5)

        # Draw Player (as a red square)
        pygame.draw.rect(SCREEN, RED, player_rect)
        
        # Draw Text HUD (Draws on the gray area below the maze)
        time_left = max(0, TIME_LIMIT_SECONDS - int(time.time() - start_time))
        hud_y = MAZE_ROWS * TILE_SIZE + 25 # Vertical center of the HUD area
        
        draw_text(SCREEN, f"Level: {level}", font_sm, WHITE, SCREEN_WIDTH - 100, hud_y)
        draw_text(SCREEN, f"Score: {score}", font_sm, WHITE, 100, hud_y)
        draw_text(SCREEN, f"Time: {time_left}", font_sm, WHITE, SCREEN_WIDTH // 2, hud_y)
        
        if time_left == 0:
            draw_text(SCREEN, "TIME UP!", font_lg, RED, SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2)

    elif game_state == "GAME_OVER":
        draw_game_over(final_score)
        
    
    # Update the full display surface
    pygame.display.flip()

    # Cap the frame rate
    clock.tick(60)

pygame.quit()
sys.exit()