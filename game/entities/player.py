import pygame
import os
from settings import *

try:
    from PIL import Image
except ImportError:
    Image = None

class Player:
    def __init__(self, x, y):
        self.rect = pygame.Rect(x, y, 48, 72)

        self.speed = PLAYER_SPEED
        self.velocity_x = 0
        self.velocity_y = 0
        self.acceleration = 0.75
        self.friction = 0.78
        self.max_fall_speed = 18

        self.on_ground = False
        self.coyote_time = 110
        self.jump_buffer_time = 130
        self.last_grounded = 0
        self.jump_pressed_at = 0

        self.facing = 1
        self.attacking = False
        self.attack_start = 0
        self.last_attack = -ATTACK_COOLDOWN
        self.attack_direction = "right" if self.facing == 1 else "left"
        self.hit_enemies = []

        self.health = PLAYER_HEALTH
        self.last_damage = 0
        self.invulnerable = False

        self.dashing = False
        self.dash_start = 0
        self.dash_duration = 180
        self.dash_cooldown = 900
        self.last_dash = -self.dash_cooldown
        self.dash_direction = 1

        self.crouching = False
        self.standing_height = 72
        self.crouching_height = 42

        self.potion_hits = 0
        self.potion_max_hits = 10
        self.potion_used = False

        asset_dir = os.path.join(os.path.dirname(__file__), "..", "assets")

        def load_gif_frames(filename):
            if Image is None:
                return []
            try:
                with Image.open(os.path.join(asset_dir, filename)) as gif:
                    frames = []
                    for frame_index in range(getattr(gif, "n_frames", 1)):
                        gif.seek(frame_index)
                        rgba_frame = gif.convert("RGBA")
                        size = rgba_frame.size
                        surface = pygame.image.fromstring(rgba_frame.tobytes(), size, "RGBA")
                        frames.append(surface)
                    return frames
            except (OSError, pygame.error):
                return []

        self.walk_frames = load_gif_frames("gato_prota.png")
        self.kick_frames = load_gif_frames("gato_chute.png")
        idle_path = os.path.join(asset_dir, "b92746ee-0f37-43e1-80bc-f9209e68a34b.png")
        try:
            self.idle_sprite = pygame.image.load(idle_path).convert_alpha()
            idle_bounds = pygame.mask.from_surface(self.idle_sprite).get_bounding_rects()
            if idle_bounds:
                self.idle_sprite = self.idle_sprite.subsurface(idle_bounds[0]).copy()
            self.idle_sprite = pygame.transform.smoothscale(self.idle_sprite, (68, 68))
        except (OSError, pygame.error):
            self.idle_sprite = None

    def start_dash(self):
        now = pygame.time.get_ticks()
        if now - self.last_dash >= self.dash_cooldown:
            keys = pygame.key.get_pressed()
            if keys[pygame.K_a] or keys[pygame.K_LEFT]:
                self.dash_direction = -1
            elif keys[pygame.K_d] or keys[pygame.K_RIGHT]:
                self.dash_direction = 1
            else:
                self.dash_direction = self.facing

            self.dashing = True
            self.dash_start = now
            self.last_dash = now
            self.velocity_x = self.dash_direction * 16
            self.velocity_y = 0

    def request_jump(self):
        self.jump_pressed_at = pygame.time.get_ticks()

    def update(self, platforms=None):
        now = pygame.time.get_ticks()
        keys = pygame.key.get_pressed()

        crouch_pressed = keys[pygame.K_s] or keys[pygame.K_DOWN]
        self.set_crouch(crouch_pressed, platforms)

        direction = 0
        if keys[pygame.K_a] or keys[pygame.K_LEFT]:
            direction -= 1
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
            direction += 1

        if self.dashing:
            if now - self.dash_start >= self.dash_duration:
                self.dashing = False
                self.velocity_x = self.dash_direction * self.speed
            else:
                self.velocity_x = self.dash_direction * 16
                direction = 0

        if not self.dashing:
            if direction:
                movement_limit = 2.5 if self.crouching else self.speed
                self.velocity_x += direction * self.acceleration
                self.velocity_x = max(-movement_limit, min(movement_limit, self.velocity_x))
                self.facing = direction
            else:
                self.velocity_x *= self.friction
                if abs(self.velocity_x) < 0.1:
                    self.velocity_x = 0

        if self.on_ground:
            self.last_grounded = now

        if now - self.jump_pressed_at <= self.jump_buffer_time:
            if now - self.last_grounded <= self.coyote_time:
                self.velocity_y = JUMP_FORCE
                self.on_ground = False
                self.jump_pressed_at = 0

        self.velocity_y = min(self.velocity_y + GRAVITY, self.max_fall_speed)

        self.rect.x += round(self.velocity_x)
        if platforms:
            self.move_and_collide_x(platforms)

        self.rect.y += round(self.velocity_y)
        if platforms:
            self.move_and_collide_y(platforms)

        self.rect.left = max(0, self.rect.left)
        self.rect.right = min(WIDTH, self.rect.right)

        if self.attacking and now - self.attack_start >= ATTACK_DURATION:
            self.attacking = False

        if now - self.last_damage >= DAMAGE_COOLDOWN:
            self.invulnerable = False

        if self.dashing and now - self.dash_start >= self.dash_duration:
            self.dashing = False

    def move_and_collide_x(self, platforms):
        for platform in platforms:
            if self.rect.colliderect(platform):
                if self.velocity_x > 0:
                    self.rect.right = platform.left
                elif self.velocity_x < 0:
                    self.rect.left = platform.right
                self.velocity_x = 0

    def move_and_collide_y(self, platforms):
        self.on_ground = False
        for platform in platforms:
            if self.rect.colliderect(platform):
                if self.velocity_y > 0:
                    self.rect.bottom = platform.top
                    self.velocity_y = 0
                    self.on_ground = True
                elif self.velocity_y < 0:
                    self.rect.top = platform.bottom
                    self.velocity_y = 0

    def collision(self, platforms):
        self.move_and_collide_x(platforms)
        self.move_and_collide_y(platforms)

    def attack(self):
        now = pygame.time.get_ticks()
        if now - self.last_attack >= ATTACK_COOLDOWN:
            keys = pygame.key.get_pressed()

            if keys[pygame.K_w] or keys[pygame.K_UP]:
                self.attack_direction = "up"
            elif keys[pygame.K_s] or keys[pygame.K_DOWN]:
                self.attack_direction = "down"
            elif keys[pygame.K_a] or keys[pygame.K_LEFT]:
                self.attack_direction = "left"
                self.facing = -1
            elif keys[pygame.K_d] or keys[pygame.K_RIGHT]:
                self.attack_direction = "right"
                self.facing = 1
            else:
                self.attack_direction = "right" if self.facing == 1 else "left"

            self.attacking = True
            self.hit_enemies = []
            self.attack_start = now
            self.last_attack = now

    def get_attack_rect(self, platforms=None):
        if not self.attacking:
            return None

        if self.attack_direction == "right":
            attack_rect = pygame.Rect(self.rect.right, self.rect.centery - 22, 90, 44)
            if platforms:
                end = attack_rect.right
                for platform in platforms:
                    if attack_rect.colliderect(platform) and platform.left >= attack_rect.left:
                        end = min(end, platform.left)
                attack_rect.width = max(0, end - attack_rect.left)

        elif self.attack_direction == "left":
            attack_rect = pygame.Rect(self.rect.left - 90, self.rect.centery - 22, 90, 44)
            if platforms:
                end = attack_rect.right
                for platform in platforms:
                    if attack_rect.colliderect(platform) and platform.right <= attack_rect.right:
                        end = min(end, platform.right)
                attack_rect.width = max(0, end - attack_rect.left)

        elif self.attack_direction == "up":
            attack_rect = pygame.Rect(self.rect.centerx - 30, self.rect.top - 85, 60, 85)
            if platforms:
                top = attack_rect.top
                for platform in platforms:
                    if attack_rect.colliderect(platform):
                        top = max(top, platform.bottom)
                attack_rect.top = top

        else:
            attack_rect = pygame.Rect(self.rect.centerx - 30, self.rect.bottom, 60, 85)
            if platforms:
                bottom = attack_rect.bottom
                for platform in platforms:
                    if attack_rect.colliderect(platform):
                        bottom = min(bottom, platform.top)
                attack_rect.bottom = bottom

        return attack_rect

    def take_damage(self, source_x=None):
        now = pygame.time.get_ticks()
        if now - self.last_damage >= DAMAGE_COOLDOWN:
            self.health -= 1
            self.last_damage = now
            self.invulnerable = True

            if source_x is not None:
                self.velocity_x = 8 if self.rect.centerx >= source_x else -8
                self.velocity_y = -7

    def apply_attack_recoil(self):
        if self.attack_direction == "right":
            self.velocity_x = -8
        elif self.attack_direction == "left":
            self.velocity_x = 8
        elif self.attack_direction == "up":
            self.velocity_y = 9
        else:
            self.velocity_y = -10

    def cut_jump(self):
        if self.velocity_y < -6:
            self.velocity_y *= 0.55

    def set_crouch(self, crouching, platforms=None):
        if crouching and self.on_ground and not self.dashing:
            if not self.crouching:
                bottom = self.rect.bottom
                self.rect.height = self.crouching_height
                self.rect.bottom = bottom
            self.crouching = True
        elif not crouching:
            if self.crouching:
                bottom = self.rect.bottom
                stand_rect = pygame.Rect(self.rect.left, bottom - self.standing_height, self.rect.width, self.standing_height)
                blocked = bool(platforms and any(stand_rect.colliderect(platform) for platform in platforms))
                if not blocked:
                    self.rect = stand_rect
                    self.crouching = False

    def register_enemy_hit(self):
        if not self.potion_used:
            self.potion_hits = min(self.potion_max_hits, self.potion_hits + 1)

    def can_use_vengeance(self):
        return self.potion_hits >= self.potion_max_hits and not self.potion_used

    def use_vengeance(self):
        if not self.can_use_vengeance():
            return False
        self.potion_hits = 0
        self.potion_used = True
        return True

    def get_hurt_rect(self):
        """Retângulo compacto usado apenas para receber ataques."""
        return pygame.Rect(
            self.rect.left + 7,
            self.rect.top + 8,
            max(1, self.rect.width - 14),
            max(1, self.rect.height - 10),
        )

    def draw(self, screen):
        now = pygame.time.get_ticks()

        if self.attacking and self.kick_frames:
            elapsed = min(now - self.attack_start, ATTACK_DURATION)
            frame_index = int(elapsed * len(self.kick_frames) / ATTACK_DURATION)
            frame_index = min(frame_index, len(self.kick_frames) - 1)
            sprite = self.kick_frames[frame_index]
        elif abs(self.velocity_x) > 0.2 and self.walk_frames:
            sprite = self.walk_frames[(now // 100) % len(self.walk_frames)]
        elif abs(self.velocity_x) <= 0.2 and not self.crouching and not self.dashing and self.idle_sprite is not None:
            sprite = self.idle_sprite
        elif self.walk_frames:
            sprite = self.walk_frames[0]
        else:
            sprite = self.kick_sprite if self.attacking and self.kick_sprite is not None else self.walk_sprite

        if sprite is not None:
            facing_sprite = sprite if self.facing >= 0 else pygame.transform.flip(sprite, True, False)

            if sprite is self.idle_sprite:
                sprite_width = 68
                sprite_height = 68
            else:
                sprite_width = 100
                sprite_height = 100
            if facing_sprite.get_width() != sprite_width or facing_sprite.get_height() != sprite_height:
                facing_sprite = pygame.transform.smoothscale(facing_sprite, (sprite_width, sprite_height))

            sprite_rect = facing_sprite.get_rect()
            content_bounds = facing_sprite.get_bounding_rect(min_alpha=1)
            transparent_bottom = max(0, facing_sprite.get_height() - content_bounds.bottom)

            sprite_rect.midbottom = (
                self.rect.centerx,
                self.rect.bottom + transparent_bottom,
            )

            if self.invulnerable:
                effect_sprite = facing_sprite.copy()
                effect_sprite.set_alpha(170)
                screen.blit(effect_sprite, sprite_rect)
            else:
                screen.blit(facing_sprite, sprite_rect)
        else:
            body_color = (28, 28, 34)
            outline_color = (8, 8, 12)
            body = pygame.Rect(self.rect.left + 8, self.rect.top + 12 if self.crouching else self.rect.top + 22, 24, 24 if self.crouching else 30)
            pygame.draw.ellipse(screen, body_color, body)
            pygame.draw.ellipse(screen, body_color, (self.rect.left + 4, self.rect.top, 32, 30))

        if self.dashing:
            trail_color = (150, 220, 255)
            if self.dash_direction == 1:
                trail_rect = pygame.Rect(self.rect.right, self.rect.top + 12, 18, 36)
            else:
                trail_rect = pygame.Rect(self.rect.left - 18, self.rect.top + 12, 18, 36)
            pygame.draw.rect(screen, trail_color, trail_rect, border_radius=8)

