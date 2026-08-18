import sys
import pygame
import math
from network import GameClient
from player import LocalPlayer, PLATFORMS, SCREEN_WIDTH, SCREEN_HEIGHT

COLOR_BG = (10, 10, 18)
COLOR_PLATFORM = (20, 24, 38)
COLOR_PLATFORM_BORDER = (99, 102, 241)
COLOR_RUNNER = (56, 189, 248)
COLOR_RUNNER_GLOW = (14, 165, 233)
COLOR_CHASER = (244, 63, 94)
COLOR_CHASER_GLOW = (225, 29, 72)
COLOR_TEXT = (241, 245, 249)
COLOR_MUTED = (148, 163, 184)
COLOR_CARD_BG = (15, 23, 42, 230)
FPS = 60

def draw_background_grid(surface, pulse_val):
    grid_size = 40
    c_val = max(10, int(25 + pulse_val * 12))
    grid_color = (20, 20, c_val)
    for y in range(0, SCREEN_HEIGHT, grid_size):
        pygame.draw.line(surface, grid_color, (0, y), (SCREEN_WIDTH, y), 1)
    for x in range(0, SCREEN_WIDTH, grid_size):
        pygame.draw.line(surface, grid_color, (x, 0), (x, SCREEN_HEIGHT), 1)

def draw_cool_square(surface, cx, cy, base_color, glow_color, is_it, tick):
    size = 36
    px, py = int(cx - 18), int(cy - 18)
    
    pulse = math.sin(tick * 0.2) * (7 if is_it else 3)
    glow_surf = pygame.Surface((90, 90), pygame.SRCALPHA)
    glow_rad = int(24 + pulse)
    if glow_rad > 0:
        pygame.draw.circle(glow_surf, (*glow_color, 45), (45, 45), glow_rad)
        surface.blit(glow_surf, (cx - 45, cy - 45))
        
    pygame.draw.rect(surface, COLOR_BG, (px, py, size, size), border_radius=4)
    pygame.draw.rect(surface, base_color, (px, py, size, size), width=3, border_radius=4)
    pygame.draw.rect(surface, COLOR_TEXT, (px + 6, py + 6, size - 12, size - 12), width=1)
    
    angle = tick * 0.05 if is_it else tick * 0.02
    for i in range(4):
        rot_a = angle + (i * (math.pi / 2))
        rx = int(cx + 25 * math.cos(rot_a))
        ry = int(cy + 25 * math.sin(rot_a))
        pygame.draw.circle(surface, base_color, (rx, ry), 2)

    pygame.draw.circle(surface, COLOR_TEXT if is_it else base_color, (int(cx), int(cy)), 3)

def main():
    target_ip = input("Enter Server IP (or Enter for Localhost): ").strip()
    if not target_ip:
        target_ip = "127.0.0.1"
    print("Joined server. Welcome!")

    pygame.init()
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.FULLSCREEN)
    pygame.display.set_caption("Neon Tag Arena – Cool tag Game")
    clock = pygame.time.Clock()
    
    font_large = pygame.font.SysFont("Courier New", 38, bold=True)
    font_medium = pygame.font.SysFont("Courier New", 20, bold=True)
    font_small = pygame.font.SysFont("Courier New", 11, bold=True)
    
    client = GameClient(target_ip)
    if not client.connect():
        pygame.quit()
        sys.exit()
        
    local_player = LocalPlayer()

    # Freeze client loop execution until server handshakes dynamic location parameters
    assigned = False
    while not assigned:
        with client.lock:
            if client.my_id in client.all_players and client.all_players[client.my_id]["x"] != -1:
                local_player.rect.x = client.all_players[client.my_id]["x"]
                local_player.rect.y = client.all_players[client.my_id]["y"]
                client.out_x = local_player.rect.x
                client.out_y = local_player.rect.y
                assigned = True
        pygame.time.wait(15)
        
    animation_tick = 0
    running = True

    while running:
        clock.tick(FPS)
        animation_tick += 1
        pulse_val = math.sin(animation_tick * 0.05)
        
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
                client.running = False

        with client.lock:
            time_left = client.time_left
            players_snapshot = dict(client.all_players)
            trail_snapshot = dict(client.trail_histories)
            is_active = getattr(client, "match_started", False)
            is_counting = getattr(client, "countdown_active", False)
            
        match_over = time_left <= 0

            
        match_over = time_left <= 0
        
        if not is_active:
            local_player.move(frozen=True)
        else:
            local_player.move(match_over)

        client.update_local_state(
            local_player.rect.x, local_player.rect.y, 
            local_player.last_dx, local_player.last_dy
        )
        
        screen.fill(COLOR_BG)
        draw_background_grid(screen, pulse_val)

        for platform in PLATFORMS:
            pygame.draw.rect(screen, COLOR_PLATFORM, platform)
            pygame.draw.rect(screen, COLOR_PLATFORM_BORDER, platform, 1)
            pygame.draw.line(screen, (129, 140, 248), platform.topleft, platform.topright, 2)

        for pid, data in players_snapshot.items():
            if pid in trail_snapshot:
                pts = trail_snapshot[pid]
                if len(pts) > 1:
                    t_col = COLOR_CHASER if data["is_it"] else COLOR_RUNNER
                    for i in range(len(pts) - 1):
                        alpha = int((i / len(pts)) * 245)
                        thick = int(1 + (i / len(pts)) * 7)
                        s = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
                        pygame.draw.line(s, (*t_col, alpha), pts[i], pts[i+1], thick)
                        screen.blit(s, (0,0))
                        
        for pid, data in players_snapshot.items():
            is_it = data["is_it"]
            base_color = COLOR_CHASER if is_it else COLOR_RUNNER
            glow_color = COLOR_CHASER_GLOW if is_it else COLOR_RUNNER_GLOW
            
            if pid == client.my_id:
                cx, cy = local_player.rect.x + 18, local_player.rect.y + 18
                label_str = "YOU (IT)" if is_it else "YOU"
            else:
                cx, cy = data["x"] + 18, data["y"] + 18
                label_str = "IT" if is_it else "PLAYER"
                
            draw_cool_square(screen, cx, cy, base_color, glow_color, is_it, animation_tick)
            
            label = font_small.render(label_str, True, COLOR_TEXT)
            lx, ly = cx - (label.get_width() // 2), cy - 42
            
            lbl_bg = pygame.Surface((label.get_width() + 10, label.get_height() + 4), pygame.SRCALPHA)
            lbl_bg.fill(COLOR_CARD_BG)
            screen.blit(lbl_bg, (lx - 5, ly - 2))
            pygame.draw.rect(screen, base_color, (lx-5, ly-2, label.get_width()+10, label.get_height()+4), 1)
            screen.blit(label, (lx, ly))

        if is_counting:
            timer_str = f"Start in: {time_left}"
            t_col = COLOR_CHASER
        else:
            m, r = time_left // 60, time_left % 60
            timer_str = f"{m:02d}:{r:02d}"
            t_col = COLOR_TEXT if time_left > 10 else COLOR_CHASER
            
        timer_surface = font_large.render(timer_str, True, t_col)
        hud_rect = pygame.Rect(SCREEN_WIDTH // 2 - 125, 15, 250, 50)
        
        hud_surface = pygame.Surface((250, 50), pygame.SRCALPHA)
        hud_surface.fill(COLOR_CARD_BG)
        screen.blit(hud_surface, (hud_rect.x, hud_rect.y))
        pygame.draw.rect(screen, COLOR_PLATFORM_BORDER, hud_rect, 1)
        
        pygame.draw.line(screen, COLOR_CHASER if time_left <= 10 else COLOR_RUNNER, (hud_rect.left, hud_rect.bottom - 2), (hud_rect.right, hud_rect.bottom - 2), 2)
        screen.blit(timer_surface, (hud_rect.centerx - timer_surface.get_width() // 2, hud_rect.centery - timer_surface.get_height() // 2))
        
        if match_over:
            overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
            overlay.fill((8, 8, 12, 240))
            screen.blit(overlay, (0, 0))
            
            am_i_it = players_snapshot.get(client.my_id, {}).get("is_it", False)
            res_head = "You lost" if am_i_it else "You won"
            res_color = COLOR_CHASER if am_i_it else COLOR_RUNNER
            sub_text = "Better luck next time" if am_i_it else "Good job"
            
            card_rect = pygame.Rect(SCREEN_WIDTH//2 - 250, SCREEN_HEIGHT//2 - 120, 500, 240)
            card_surface = pygame.Surface((500, 240), pygame.SRCALPHA)
            card_surface.fill(COLOR_CARD_BG)
            screen.blit(card_surface, (card_rect.x, card_rect.y))
            pygame.draw.rect(screen, res_color, card_rect, 2)
            
            head_surf = font_large.render(res_head, True, res_color)
            sub_surf = font_medium.render(sub_text, True, COLOR_TEXT)
            screen.blit(head_surf, (card_rect.centerx - head_surf.get_width()//2, card_rect.top + 40))
            screen.blit(sub_surf, (card_rect.centerx - sub_surf.get_width()//2, card_rect.top + 110))
            
        pygame.display.flip()
    pygame.quit()

if __name__ == "__main__":
    main()