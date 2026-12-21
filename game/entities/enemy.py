import pygame
import math
import random
import os


class Projectile:
    def __init__(self, x, y, vx, vy, radius=10):
        self.rect = pygame.Rect(x - radius, y - radius, radius * 2, radius * 2)
        self.vx = vx
        self.vy = vy
        self.alive = True

    def update(self, platforms=None):
        self.rect.x += round(self.vx)
        self.rect.y += round(self.vy)

        if platforms:
            for platform in platforms:
                if self.rect.colliderect(platform):
                    self.alive = False
                    break

        if self.rect.right < 0 or self.rect.left > 1280 or self.rect.bottom < 0 or self.rect.top > 720:
            self.alive = False

    def draw(self, screen):
        pygame.draw.ellipse(screen, (255, 90, 40), self.rect)
        pygame.draw.circle(screen, (255, 210, 90), self.rect.center, max(4, self.rect.width // 4))


class Hairball:
    def __init__(self, x, y, vx, vy, radius=9):
        self.rect = pygame.Rect(x - radius, y - radius, radius * 2, radius * 2)
        self.vx = vx
        self.vy = vy
        self.alive = True

    def update(self, platforms=None):
        self.rect.x += round(self.vx)
        self.rect.y += round(self.vy)
        self.vy += 0.08

        if platforms:
            for platform in platforms:
                if self.rect.colliderect(platform):
                    self.alive = False
                    break

        if self.rect.right < 0 or self.rect.left > 1280 or self.rect.bottom < 0 or self.rect.top > 720:
            self.alive = False

    def draw(self, screen):
        pygame.draw.circle(screen, (180, 155, 130), self.rect.center, self.rect.width // 2)
        pygame.draw.circle(screen, (220, 205, 180), (self.rect.centerx - 3, self.rect.centery - 3), 3)


class Enemy:
    def __init__(self, x, y, stationary=False, patrol_bounds=None, random_movement=True):
        # Hitbox alinhada ao tamanho visível do rato após recortar a transparência.
        self.rect = pygame.Rect(x, y, 70, 25)
        self.sprite = self.load_rat_sprite()
        self.health = 3
        self.alive = True
        self.speed = 2
        self.detection_range = 300
        self.facing = -1
        self.knockback_x = 0
        self.stationary = stationary
        self.patrol_bounds = patrol_bounds
        self.random_movement = random_movement
        self.projectiles = []
        self.last_hairball = pygame.time.get_ticks() - 1000

        # Movimento aleatório para ratos que não ficam parados.
        self.move_direction = random.choice((-1, 1))
        self.next_move_change = pygame.time.get_ticks() + random.randint(600, 1800)

    def update(self, player, platforms=None):
        if not self.alive:
            return

        now = pygame.time.get_ticks()
        distance = player.rect.centerx - self.rect.centerx

        if abs(self.knockback_x) > 0.15:
            self.rect.x += round(self.knockback_x)
            self.knockback_x *= 0.78
        else:
            self.knockback_x = 0

        if not self.stationary:
            if self.patrol_bounds:
                if abs(self.knockback_x) < 1:
                    left, right = self.patrol_bounds

                    if self.rect.left <= left:
                        self.rect.left = left
                        self.move_direction = 1
                    elif self.rect.right >= right:
                        self.rect.right = right
                        self.move_direction = -1

                    patrol_speed = 1
                    self.rect.x += self.move_direction * patrol_speed
                    self.facing = self.move_direction

            elif self.random_movement:
                if now >= self.next_move_change:
                    # Direção e velocidade aleatórias para ratos com movimento permitido.
                    self.move_direction = random.choice((-1, 0, 1))
                    self.speed = random.randint(1, 3)
                    self.next_move_change = now + random.randint(600, 1800)

                if abs(self.knockback_x) < 1:
                    self.rect.x += self.move_direction * self.speed
                    if self.move_direction != 0:
                        self.facing = self.move_direction
        elif abs(distance) < 520:
            self.facing = 1 if distance > 0 else -1

        if self.patrol_bounds:
            left, right = self.patrol_bounds
            self.rect.x = max(left, min(right - self.rect.width, self.rect.x))
        else:
            if self.rect.left <= 0:
                self.rect.left = 0
                self.move_direction = 1
            elif self.rect.right >= 1240:
                self.rect.right = 1240
                self.move_direction = -1
            self.rect.x = max(0, min(1240, self.rect.x))

        if self.stationary and abs(distance) < 520 and now - self.last_hairball >= 2200:
            dy = player.rect.centery - self.rect.centery
            length = max(1, math.hypot(distance, dy))
            speed = 5.5
            self.projectiles.append(Hairball(
                self.rect.centerx,
                self.rect.centery,
                distance / length * speed,
                dy / length * speed,
            ))
            self.last_hairball = now

        for hairball in self.projectiles:
            hairball.update(platforms)
        self.projectiles = [hairball for hairball in self.projectiles if hairball.alive]

        if platforms:
            for platform in platforms:
                horizontal_overlap = (
                    self.rect.right > platform.left
                    and self.rect.left < platform.right
                )
                if horizontal_overlap:
                    distance_to_top = abs(self.rect.bottom - platform.top)
                    if distance_to_top <= 5:
                        self.rect.bottom = platform.top
                        break

    def take_damage(self, source_x=None, damage=1):
        self.health -= damage
        if source_x is not None:
            self.knockback_x = 7 if self.rect.centerx >= source_x else -7
        if self.health <= 0:
            self.alive = False

    def draw(self, screen):
        if self.alive:
            if self.sprite is not None:
                sprite = self.sprite
                if self.facing < 0:
                    sprite = pygame.transform.flip(sprite, True, False)
                screen.blit(sprite, self.rect)
            else:
                pygame.draw.ellipse(screen, (150, 85, 75), self.rect)

            for hairball in self.projectiles:
                hairball.draw(screen)

    @staticmethod
    def load_rat_sprite():
        project_folder = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        image_path = os.path.join(project_folder, "assets", "rato.png")
        if not os.path.isfile(image_path):
            return None

        try:
            image = pygame.image.load(image_path).convert_alpha()
            bounds = pygame.mask.from_surface(image).get_bounding_rects()
            if bounds:
                image = image.subsurface(bounds[0]).copy()
            return pygame.transform.smoothscale(image, (70, 25))
        except pygame.error:
            return None


class VengefulSpiritCat:
    """Um espírito vingativo em forma de gato."""

    def __init__(self, x, y):
        self.rect = pygame.Rect(x, y, 46, 52)
        self.health = 4
        self.max_health = 4
        self.alive = True
        self.speed = 2
        self.facing = -1
        self.knockback_x = 0

    def update(self, player):
        if not self.alive:
            return

        dx = player.rect.centerx - self.rect.centerx
        self.facing = 1 if dx > 0 else -1

        if abs(self.knockback_x) > 0.15:
            self.rect.x += round(self.knockback_x)
            self.knockback_x *= 0.78
        else:
            self.knockback_x = 0
            if abs(dx) > 55:
                self.rect.x += self.facing * self.speed

        self.rect.y += round(math.sin(pygame.time.get_ticks() * 0.004) * 0.8)
        self.rect.x = max(0, min(1234, self.rect.x))

    def take_damage(self, source_x=None, damage=1):
        self.health -= damage
        if source_x is not None:
            self.knockback_x = 8 if self.rect.centerx >= source_x else -8
        if self.health <= 0:
            self.alive = False

    def draw(self, screen):
        if not self.alive:
            return

        ghost = (145, 210, 255)
        pale = (215, 245, 255)
        dark = (55, 75, 120)
        body = pygame.Rect(self.rect.left + 8, self.rect.top + 18, 30, 34)
        pygame.draw.ellipse(screen, ghost, body)
        pygame.draw.ellipse(screen, ghost, (self.rect.left + 4, self.rect.top + 5, 38, 32))

        ear_y = self.rect.top - 8
        pygame.draw.polygon(screen, ghost, [(self.rect.left + 8, self.rect.top + 12), (self.rect.left + 14, ear_y), (self.rect.left + 20, self.rect.top + 12)])
        pygame.draw.polygon(screen, ghost, [(self.rect.right - 20, self.rect.top + 12), (self.rect.right - 14, ear_y), (self.rect.right - 8, self.rect.top + 12)])

        eye_x = self.rect.right - 18 if self.facing == 1 else self.rect.left + 11
        pygame.draw.ellipse(screen, pale, (eye_x, self.rect.top + 16, 7, 9))
        pygame.draw.ellipse(screen, dark, (eye_x + 2, self.rect.top + 18, 3, 5))

        tail_side = 1 if self.facing == 1 else -1
        pygame.draw.line(screen, ghost, (self.rect.centerx - tail_side * 14, self.rect.bottom - 8), (self.rect.centerx - tail_side * 34, self.rect.bottom - 24), 7)


class Boss:
    def __init__(self, x, y):
        self.rect = pygame.Rect(x, y, 150, 150)
        self.health = 16
        self.max_health = 16
        self.alive = True
        self.projectiles = []
        self.state = "idle"
        self.state_end = 0
        self.next_attack = pygame.time.get_ticks() + 1600
        self.attack_index = 0
        self.base_y = y
        self.velocity_y = 0
        self.facing = -1
        self.shockwaves = []
        self.fire_particles = []
        self.sprite = self.load_boss_sprite()

    def update(self, player, platforms=None):
        if not self.alive:
            return

        now = pygame.time.get_ticks()
        distance = player.rect.centerx - self.rect.centerx
        self.facing = 1 if distance > 0 else -1

        if self.state == "idle" and now >= self.next_attack:
            attacks = ("shoot", "charge")
            attack = attacks[self.attack_index % len(attacks)]
            self.attack_index += 1
            if attack == "shoot":
                self.start_shoot_windup()
            else:
                self.start_charge(player)

        elif self.state == "shoot_windup":
            for _ in range(4):
                self.fire_particles.append({
                    "x": self.rect.centerx + random.randint(-20, 20),
                    "y": self.rect.centery + random.randint(-8, 15),
                    "vx": random.uniform(-0.8, 0.8),
                    "vy": random.uniform(-3.2, -1.2),
                    "life": random.randint(420, 700),
                    "start": now,
                    "size": random.randint(5, 11),
                })
            if now >= self.state_end:
                self.shoot_fire(player)

        elif self.state == "charge_windup":
            if now >= self.state_end:
                self.state = "charge"
                self.state_end = now + 750

        elif self.state == "charge":
            self.rect.x += self.facing * 10
            self.rect.x = max(0, min(1130, self.rect.x))

            if now >= self.state_end:
                self.finish_attack(now)

        for projectile in self.projectiles:
            projectile.update(platforms)
        self.projectiles = [p for p in self.projectiles if p.alive]

        for particle in self.fire_particles:
            particle["x"] += particle["vx"]
            particle["y"] += particle["vy"]
            particle["vy"] += 0.035
        self.fire_particles = [p for p in self.fire_particles
                              if now - p["start"] < p["life"]]

        for wave in self.shockwaves:
            if wave["left"]:
                wave["x"] -= 7
            else:
                wave["x"] += 7

            if platforms:
                wave_rect = pygame.Rect(wave["x"] - 18, 632, 36, 18)
                for platform in platforms:
                    if platform.bottom < 650 and wave_rect.colliderect(platform):
                        wave["life"] = 0
                        break

        self.shockwaves = [w for w in self.shockwaves
                           if now - w["start"] < w["life"] and 0 <= w["x"] <= 1280]

    def start_shoot_windup(self):
        now = pygame.time.get_ticks()
        self.state = "shoot_windup"
        self.state_end = now + 2000

    def shoot_fire(self, player):
        now = pygame.time.get_ticks()
        dx = player.rect.centerx - self.rect.centerx
        dy = player.rect.centery - self.rect.centery

        for angle_offset in (-0.28, 0, 0.28):
            base_angle = math.atan2(dy, dx) + angle_offset
            speed = 6
            self.projectiles.append(Projectile(
                self.rect.centerx,
                self.rect.centery,
                math.cos(base_angle) * speed,
                math.sin(base_angle) * speed,
            ))

        self.state = "idle"
        self.next_attack = now + 2300

    def start_charge(self, player):
        now = pygame.time.get_ticks()
        self.state = "charge_windup"
        self.state_end = now + 700

    def finish_attack(self, now):
        self.state = "idle"
        self.next_attack = now + 1200

    def take_damage(self, damage=1):
        self.health -= damage
        if self.health <= 0:
            self.health = 0
            self.alive = False

    def draw(self, screen):
        if not self.alive:
            return

        original_x, original_y = self.rect.topleft
        if self.state in ("charge_windup", "shoot_windup"):
            intensity = 7 if self.state == "charge_windup" else 3
            self.rect.topleft = (
                original_x + random.randint(-intensity, intensity),
                original_y + random.randint(-intensity, intensity),
            )

        if self.sprite is not None:
            sprite = self.sprite
            if self.facing < 0:
                sprite = pygame.transform.flip(sprite, True, False)
            screen.blit(sprite, self.rect)

        else:
            orange = (218, 112, 45)
            orange_light = (245, 155, 75)
            white = (255, 248, 225)
            dark = (70, 38, 32)

            pygame.draw.ellipse(screen, orange, (self.rect.left + 8, self.rect.top + 34, 80, 66))
            pygame.draw.ellipse(screen, orange_light, (self.rect.left + 24, self.rect.top + 48, 48, 44))
            pygame.draw.ellipse(screen, white, (self.rect.left + 28, self.rect.top + 52, 40, 40))
            pygame.draw.ellipse(screen, orange, (self.rect.left + 5, self.rect.top + 2, 86, 58))

            ear_y = self.rect.top - 18
            pygame.draw.polygon(screen, orange, [(self.rect.left + 8, self.rect.top + 20), (self.rect.left + 22, ear_y), (self.rect.left + 34, self.rect.top + 18)])
            pygame.draw.polygon(screen, orange, [(self.rect.right - 34, self.rect.top + 18), (self.rect.right - 22, ear_y), (self.rect.right - 8, self.rect.top + 20)])

            eye_y = self.rect.top + 20
            pygame.draw.ellipse(screen, (255, 220, 115), (self.rect.left + 20, eye_y, 22, 14))
            pygame.draw.ellipse(screen, (255, 220, 115), (self.rect.right - 42, eye_y, 22, 14))
            pygame.draw.ellipse(screen, dark, (self.rect.left + 28, eye_y + 3, 6, 9))
            pygame.draw.ellipse(screen, dark, (self.rect.right - 34, eye_y + 3, 6, 9))

        if self.state == "charge" and self.sprite is not None:
            pygame.draw.ellipse(screen, (255, 145, 55), self.rect.inflate(12, 12), 5)

        self.rect.topleft = (original_x, original_y)

        for projectile in self.projectiles:
            projectile.draw(screen)

        for wave in self.shockwaves:
            wave_rect = pygame.Rect(wave["x"] - 18, 632, 36, 18)
            pygame.draw.ellipse(screen, (255, 170, 80), wave_rect)

        for particle in self.fire_particles:
            pygame.draw.circle(screen, (255, 100, 20), (int(particle["x"]), int(particle["y"])), particle["size"])
            pygame.draw.circle(screen, (255, 220, 90), (int(particle["x"]), int(particle["y"])), max(2, particle["size"] // 2))

    @staticmethod
    def load_boss_sprite():
        project_folder = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        image_path = os.path.join(project_folder, "assets", "pixilart-drawing.png")
        if not os.path.isfile(image_path):
            return None

        try:
            image = pygame.image.load(image_path).convert_alpha()
            bounds = pygame.mask.from_surface(image).get_bounding_rects()
            if bounds:
                image = image.subsurface(bounds[0]).copy()
            return pygame.transform.scale(image, (150, 150))
        except pygame.error:
            return None

    @staticmethod
    def load_rat_sprite():
        project_folder = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        image_path = os.path.join(project_folder, "assets", "rato.png")
        if not os.path.isfile(image_path):
            return None

        try:
            image = pygame.image.load(image_path).convert_alpha()
            bounds = pygame.mask.from_surface(image).get_bounding_rects()
            if bounds:
                image = image.subsurface(bounds[0]).copy()
            return pygame.transform.smoothscale(image, (70, 25))
        except pygame.error:
            return None
