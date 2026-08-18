import pygame

SCREEN_WIDTH = 1470
SCREEN_HEIGHT = 956
GRAVITY = 3.2
PLAYER_SPEED = 22.0
JUMP_FORCE = -40
COYOTE_TIME_LIMIT = 100 
JUMP_BUFFER_LIMIT = 150 

# Permanently locked back to your original classic platform layout design
PLATFORMS = [
    pygame.Rect(0, SCREEN_HEIGHT - 60, SCREEN_WIDTH, 30),
    pygame.Rect(176, 733, 323, 25),
    pygame.Rect(969, 733, 323, 25),
    pygame.Rect(559, 542, 353, 25),
    pygame.Rect(118, 351, 382, 25),
    pygame.Rect(969, 351, 382, 25)
]

class LocalPlayer:
    def __init__(self):
        self.rect = pygame.Rect(-100, -100, 36, 36)
        self.vel_y = 0
        self.is_grounded = False
        self.last_dx = 0
        self.last_dy = 0
        self.time_left_ground = 0
        self.last_jump_pressed_time = 0

    def move(self, frozen):
        if frozen:
            self.last_dx, self.last_dy = 0, 0
            return
            
        keys = pygame.key.get_pressed()
        dx = 0
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            dx = -PLAYER_SPEED
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            dx = PLAYER_SPEED
            
        current_time = pygame.time.get_ticks()
        
        up_key = (keys[pygame.K_SPACE] or keys[pygame.K_UP] or keys[pygame.K_w])
        if up_key:
            self.last_jump_pressed_time = current_time
            
        time_since_jump_press = current_time - self.last_jump_pressed_time
        jump_input_buffered = time_since_jump_press <= JUMP_BUFFER_LIMIT
        
        time_since_grounded = current_time - self.time_left_ground
        can_coyote_jump = time_since_grounded <= COYOTE_TIME_LIMIT
        
        if jump_input_buffered and (self.is_grounded or can_coyote_jump):
            self.vel_y = JUMP_FORCE
            self.is_grounded = False
            self.time_left_ground = 0 
            self.last_jump_pressed_time = 0 
            
        self.vel_y += GRAVITY
        dy = self.vel_y
        
        self.rect.x = max(0, min(self.rect.x + dx, SCREEN_WIDTH - 36))
        for platform in PLATFORMS:
            if platform.colliderect(self.rect):
                if dx > 0: self.rect.right = platform.left
                elif dx < 0: self.rect.left = platform.right
                    
        self.rect.y += dy
        was_grounded = self.is_grounded
        self.is_grounded = False
        
        for platform in PLATFORMS:
            if platform.colliderect(self.rect):
                if dy > 0:
                    self.rect.bottom = platform.top
                    self.vel_y = 0
                    self.is_grounded = True
                elif dy < 0:
                    self.rect.top = platform.bottom
                    self.vel_y = 0
                    
        if was_grounded and not self.is_grounded:
            self.time_left_ground = current_time
        
        self.last_dx = dx
        self.last_dy = dy