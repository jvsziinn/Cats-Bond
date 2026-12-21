import pygame
import sys
import os

from settings import *
from entities.player import Player
from entities.enemy import Enemy, Boss
from world.level import Level

pygame.init()

# Configurar ícone e tela inicial
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption(TITLE)

menu_candidates = (
    os.path.join("assets", "foto.png"),
    os.path.join("assets", "logo_do_jogo.png"),
)
menu_image = None
for menu_path in menu_candidates:
    if os.path.isfile(menu_path):
        try:
            menu_image = pygame.image.load(menu_path).convert_alpha()
            pygame.display.set_icon(pygame.transform.smoothscale(menu_image, (128, 128)))
            break
        except pygame.error:
            menu_image = None

clock = pygame.time.Clock()
font = pygame.font.SysFont("Arial", 28)
large_font = pygame.font.SysFont("Arial", 72, bold=True)

level = Level()


def reset_game():
    level.set_phase("initial")
    enemies = [
        Enemy(1120, 625, stationary=False, patrol_bounds=(1080, 1180), random_movement=True),
        Enemy(680, 385, stationary=True, patrol_bounds=(620, 820)),
        Enemy(300, 435, stationary=True, patrol_bounds=(200, 380)),
        Enemy(470, 625, stationary=False, patrol_bounds=(360, 1280)),
    ]
    return Player(100, 560), enemies, None, "playing"


player, enemies, boss, game_state = reset_game()
game_state = "menu"
vengeance_effect = None
spirit_projectile = None


def start_game():
    global player, enemies, boss, game_state, vengeance_effect, spirit_projectile
    player, enemies, boss, game_state = reset_game()
    vengeance_effect = None
    spirit_projectile = None


def draw_cat_health(screen, x, y, current_health, maximum_health):
    icon_width = 38
    for index in range(maximum_health):
        cx = x + index * (icon_width + 8) + icon_width // 2
        alive = index < current_health
        fur = (245, 238, 205) if alive else (70, 68, 82)
        eye = (45, 45, 55) if alive else (35, 35, 42)

        pygame.draw.ellipse(screen, fur, (cx - 16, y + 5, 32, 28))
        pygame.draw.polygon(screen, fur, [(cx - 15, y + 8), (cx - 10, y - 4), (cx - 2, y + 8)])
        pygame.draw.polygon(screen, fur, [(cx + 2, y + 8), (cx + 10, y - 4), (cx + 15, y + 8)])
        pygame.draw.ellipse(screen, eye, (cx - 9, y + 14, 5, 7))
        pygame.draw.ellipse(screen, eye, (cx + 4, y + 14, 5, 7))
        pygame.draw.ellipse(screen, (230, 150, 150) if alive else (90, 82, 95), (cx - 4, y + 25, 8, 4))


def draw_potion(screen, x, y, hits, maximum, used):
    pygame.draw.rect(screen, (75, 65, 95), (x + 12, y, 24, 12), border_radius=5)
    pygame.draw.rect(screen, (210, 210, 225), (x + 15, y - 8, 18, 11), border_radius=4)

    bottle = pygame.Rect(x, y + 8, 48, 60)
    pygame.draw.ellipse(screen, (95, 95, 120), bottle, 4)

    ratio = 0 if used else hits / maximum
    fill_height = int(44 * ratio)
    if fill_height > 0:
        fill_rect = pygame.Rect(x + 6, y + 58 - fill_height, 36, fill_height)
        pygame.draw.ellipse(screen, (255, 255, 255), fill_rect)

    label = font.render("E", True, (255, 255, 255))
    screen.blit(label, (x + 18, y + 24))


def draw_vengeance_cat(screen, rect, facing):
    ghost = (180, 225, 255)
    glow = (120, 90, 220)
    cat_rect = pygame.Rect(rect.centerx - 28, rect.centery - 30, 56, 60)
    pygame.draw.ellipse(screen, glow, cat_rect.inflate(18, 18))
    pygame.draw.ellipse(screen, ghost, (cat_rect.left + 8, cat_rect.top + 20, 40, 40))
    pygame.draw.ellipse(screen, ghost, (cat_rect.left + 5, cat_rect.top + 2, 46, 38))
    tail_side = 1 if facing == 1 else -1
    pygame.draw.line(screen, ghost, (cat_rect.centerx - tail_side * 18, cat_rect.bottom - 12), (cat_rect.centerx - tail_side * 42, cat_rect.bottom - 30), 8)


while True:
    clock.tick(FPS)

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit()
            sys.exit()

        if event.type == pygame.MOUSEBUTTONDOWN:
            if game_state == "menu":
                start_game()

        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                if game_state == "menu":
                    start_game()
                elif event.key == pygame.K_SPACE and game_state == "playing":
                    player.request_jump()
            if event.key == pygame.K_j:
                if game_state == "playing":
                    player.attack()
            if event.key == pygame.K_r:
                if game_state in ("gameover", "victory"):
                    player, enemies, boss, game_state = reset_game()
                    vengeance_effect = None
                    spirit_projectile = None
            if event.key == pygame.K_e:
                if game_state == "playing" and player.use_vengeance():
                    facing = player.facing
                    projectile_x = player.rect.centerx if facing == 1 else player.rect.centerx - 56
                    spirit_projectile = {
                        "rect": pygame.Rect(projectile_x, player.rect.centery - 30, 56, 60),
                        "vx": facing * 18,
                        "facing": facing,
                        "hit_targets": [],
                    }
                    vengeance_effect = {"end": pygame.time.get_ticks() + 1200, "facing": facing}
            if event.key in (pygame.K_LSHIFT, pygame.K_RSHIFT):
                if game_state == "playing":
                    player.start_dash()

    if game_state == "playing":
        player.update(level.platforms)

        if spirit_projectile is not None:
            projectile_rect = spirit_projectile["rect"]
            projectile_rect.x += spirit_projectile["vx"]

            for enemy in enemies:
                if enemy.alive and projectile_rect.colliderect(enemy.rect):
                    if enemy not in spirit_projectile["hit_targets"]:
                        enemy.take_damage(player.rect.centerx, 5)
                        spirit_projectile["hit_targets"].append(enemy)

            if boss is not None and boss.alive and projectile_rect.colliderect(boss.rect):
                if boss not in spirit_projectile["hit_targets"]:
                    boss.take_damage(5)
                    spirit_projectile["hit_targets"].append(boss)

            if projectile_rect.right < 0 or projectile_rect.left > WIDTH:
                spirit_projectile = None
                vengeance_effect = None
            elif level.phase == "boss" and projectile_rect.collidelist(level.platforms) != -1:
                spirit_projectile = None
                vengeance_effect = None

        for enemy in enemies:
            enemy.update(player, level.platforms)

        hurt_rect = player.get_hurt_rect()
        for enemy in enemies:
            if enemy.alive and hurt_rect.colliderect(enemy.rect):
                player.take_damage(enemy.rect.centerx)

            for hairball in enemy.projectiles:
                if hairball.alive and hurt_rect.colliderect(hairball.rect):
                    hairball.alive = False
                    player.take_damage(enemy.rect.centerx)

        all_enemies_defeated = all(not enemy.alive for enemy in enemies)

        if all_enemies_defeated and boss is None:
            if level.initial_door and player.rect.colliderect(level.initial_door):
                level.set_phase("boss")
                player.rect.topleft = (100, 560)
                player.velocity_x = 0
                player.velocity_y = 0
                boss = Boss(1080, 500)

        if boss is not None:
            boss.update(player, level.platforms)
            hurt_rect = player.get_hurt_rect()

            if boss.alive and hurt_rect.colliderect(boss.rect):
                player.take_damage(boss.rect.centerx)

            for projectile in boss.projectiles:
                if projectile.alive and hurt_rect.colliderect(projectile.rect):
                    projectile.alive = False
                    player.take_damage(boss.rect.centerx)

            for wave in boss.shockwaves:
                wave_rect = pygame.Rect(wave["x"] - 18, 632, 36, 18)
                if hurt_rect.colliderect(wave_rect):
                    player.take_damage(wave["x"])

            boss.projectiles = [p for p in boss.projectiles if p.alive]

        attack_rect = player.get_attack_rect(level.platforms)
        if attack_rect:
            for enemy in enemies:
                if enemy.alive and attack_rect.colliderect(enemy.rect):
                    if enemy not in player.hit_enemies:
                        enemy.take_damage(player.rect.centerx)
                        player.register_enemy_hit()
                        player.hit_enemies.append(enemy)
                        player.apply_attack_recoil()

            if boss is not None and boss.alive and attack_rect.colliderect(boss.rect):
                if boss not in player.hit_enemies:
                    boss.take_damage()
                    player.register_enemy_hit()
                    player.hit_enemies.append(boss)
                    player.apply_attack_recoil()

        if player.health <= 0:
            game_state = "gameover"
        elif boss is not None and not boss.alive:
            game_state = "victory"

    if spirit_projectile is not None:
        if player.facing == 1:
            spirit_projectile["rect"].x += spirit_projectile["vx"]
            if spirit_projectile["rect"].x > WIDTH:
                spirit_projectile = None
        else:
            spirit_projectile["rect"].x -= spirit_projectile["vx"]
            if spirit_projectile["rect"].x < -spirit_projectile["rect"].width:
                spirit_projectile = None

    all_enemies_defeated = all(not enemy.alive for enemy in enemies)
    screen.fill(BACKGROUND)
    level.draw(screen, door_unlocked=all_enemies_defeated)

    player.draw(screen)
    for enemy in enemies:
        enemy.draw(screen)
    if boss is not None:
        boss.draw(screen)

    draw_cat_health(screen, 20, 20, player.health, PLAYER_HEALTH)
    draw_potion(screen, 20, 72, player.potion_hits, player.potion_max_hits, player.potion_used)

    if spirit_projectile is not None:
        draw_vengeance_cat(
            screen,
            spirit_projectile["rect"],
            spirit_projectile["facing"],
        )

    if boss is None:
        living_enemies = sum(enemy.alive for enemy in enemies)
        enemy_bar_width = 220
        pygame.draw.rect(screen, (70, 70, 90), (WIDTH - enemy_bar_width - 20, 20, enemy_bar_width, 18), border_radius=8)
        pygame.draw.rect(screen, (210, 70, 90), (WIDTH - enemy_bar_width - 20, 20, enemy_bar_width * living_enemies / len(enemies), 18), border_radius=8)
        screen.blit(font.render(f"Gatos inimigos: {living_enemies}/4", True, WHITE), (WIDTH - 260, 44))

    if boss is not None and boss.alive:
        boss_width = 420
        boss_x = (WIDTH - boss_width) // 2
        pygame.draw.rect(screen, (55, 45, 70), (boss_x, 22, boss_width, 24), border_radius=10)
        pygame.draw.rect(screen, (180, 70, 230), (boss_x, 22, boss_width * boss.health / boss.max_health, 24), border_radius=10)
        boss_label = font.render("BOSS FINAL", True, WHITE)
        screen.blit(boss_label, (boss_x + boss_width // 2 - boss_label.get_width() // 2, 52))

    if all_enemies_defeated and boss is None:
        tip = font.render("Porta aberta - entre na sala do boss", True, (255, 210, 120))
        screen.blit(tip, (WIDTH // 2 - tip.get_width() // 2, 100))

    if game_state == "gameover":
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((8, 8, 15, 220))
        screen.blit(overlay, (0, 0))

        title = large_font.render("GAME OVER", True, (255, 90, 90))
        screen.blit(title, (WIDTH // 2 - title.get_width() // 2, HEIGHT // 2 - 100))

        prompt = font.render("Pressione R para tentar novamente", True, WHITE)
        screen.blit(prompt, (WIDTH // 2 - prompt.get_width() // 2, HEIGHT // 2 + 20))

    elif game_state == "victory":
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((8, 8, 15, 180))
        screen.blit(overlay, (0, 0))

        title = large_font.render("VITÓRIA!", True, (120, 255, 170))
        screen.blit(title, (WIDTH // 2 - title.get_width() // 2, HEIGHT // 2 - 100))

        prompt = font.render("Pressione R para jogar novamente", True, WHITE)
        screen.blit(prompt, (WIDTH // 2 - prompt.get_width() // 2, HEIGHT // 2 + 20))

    else:
        phase_name = "FASE 1 - BOSQUE SOMBRIO" if level.phase == "initial" else "FASE 2 - ARENA DO BOSS"
        phase_label = font.render(phase_name, True, (210, 210, 225))
        screen.blit(phase_label, (WIDTH // 2 - phase_label.get_width() // 2, 18))

        controls = font.render("A/D mover  |  Shift dash  |  W/S + J garras  |  ESPAÇO pular", True, (190, 190, 205))
        screen.blit(controls, (WIDTH // 2 - controls.get_width() // 2, HEIGHT - 35))

    if game_state == "menu":
        screen.fill(BACKGROUND)
        if menu_image is not None:
            scale = min(WIDTH / menu_image.get_width(), HEIGHT / menu_image.get_height())
            menu_width = int(menu_image.get_width() * scale)
            menu_height = int(menu_image.get_height() * scale)
            menu_background = pygame.transform.smoothscale(menu_image, (menu_width, menu_height))
            screen.blit(menu_background, ((WIDTH - menu_width) // 2, (HEIGHT - menu_height) // 2))

        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((8, 8, 18, 105))
        screen.blit(overlay, (0, 0))

        title = large_font.render("CATS BOUND", True, (255, 255, 255))
        title_shadow = large_font.render("CATS BOUND", True, (20, 20, 28))
        title_x = (WIDTH - title.get_width()) // 2
        screen.blit(title_shadow, (title_x + 4, 74 + 4))
        screen.blit(title, (title_x, 74))

        prompt = font.render("PRESSIONE ENTER OU ESPAÇO PARA INICIAR", True, (255, 235, 180))
        prompt_box = pygame.Rect((WIDTH - prompt.get_width()) // 2 - 24, HEIGHT - 100, prompt.get_width() + 48, 54)
        pygame.draw.rect(screen, (20, 20, 28, 220), prompt_box, border_radius=12)
        screen.blit(prompt, (prompt_box.centerx - prompt.get_width() // 2, prompt_box.centery - prompt.get_height() // 2))

    pygame.display.flip()

    if game_state == "menu":
        continue

pygame.quit()