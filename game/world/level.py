import os
import pygame


class Level:
    def __init__(self):
        self.phase = "initial"
        self.initial_background = None
        self.boss_background = None

        project_folder = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

        for phase_name, attribute_name in (
            ("fase1.png", "initial_background"),
            ("fase2.png", "boss_background"),
        ):
            image_path = os.path.join(project_folder, "assets", phase_name)
            if os.path.isfile(image_path):
                try:
                    image = pygame.image.load(image_path).convert_alpha()

                    # Remove molduras externas claras da imagem.
                    left, top = image.get_width(), image.get_height()
                    right, bottom = 0, 0
                    for y in range(0, image.get_height(), 2):
                        for x in range(0, image.get_width(), 2):
                            r, g, b, a = image.get_at((x, y))
                            is_border = a == 0 or (r > 245 and g > 245 and b > 245)
                            if not is_border:
                                left = min(left, x)
                                top = min(top, y)
                                right = max(right, x)
                                bottom = max(bottom, y)

                    if right > left and bottom > top:
                        image = image.subsurface(
                            pygame.Rect(left, top, right - left + 1, bottom - top + 1)
                        ).copy()

                    setattr(self, attribute_name, image)
                except pygame.error:
                    setattr(self, attribute_name, None)

        self.initial_platforms = [
            pygame.Rect(0, 580, 360, 140),
            pygame.Rect(360, 650, 920, 70),
            pygame.Rect(200, 460, 180, 25),
            pygame.Rect(620, 410, 200, 25),
        ]
        self.boss_platforms = [
            pygame.Rect(0, 650, 1280, 70),
            pygame.Rect(220, 500, 240, 24),
            pygame.Rect(520, 390, 240, 24),
            pygame.Rect(820, 500, 240, 24),
        ]
        self.platforms = self.initial_platforms
        self.initial_door = pygame.Rect(1180, 520, 70, 130)

    def set_phase(self, phase):
        self.phase = phase
        self.platforms = self.boss_platforms if phase == "boss" else self.initial_platforms
        self.initial_door = pygame.Rect(1180, 520, 70, 130) if phase == "initial" else None

    def draw(self, screen, door_unlocked=False):
        width = screen.get_width()
        height = screen.get_height()

        if self.phase == "boss":
            top = (18, 12, 32)
            bottom = (34, 24, 58)
        else:
            top = (118, 178, 196)
            bottom = (66, 112, 78)

        for y in range(height):
            ratio = y / height
            color = tuple(int(top[i] * (1 - ratio) + bottom[i] * ratio) for i in range(3))
            pygame.draw.line(screen, color, (0, y), (width, y))

        if self.phase == "boss":
            if self.boss_background is not None:
                source = self.boss_background
                scale = max(width / source.get_width(), height / source.get_height())
                display_width = int(source.get_width() * scale)
                display_height = int(source.get_height() * scale)
                background = pygame.transform.smoothscale(
                    source,
                    (display_width, display_height),
                )
                screen.blit(background, ((width - display_width) // 2, (height - display_height) // 2))

        if self.phase == "initial":
            if self.initial_background is not None:
                source = self.initial_background
                scale = max(width / source.get_width(), height / source.get_height())
                display_width = int(source.get_width() * scale)
                display_height = int(source.get_height() * scale)
                background = pygame.transform.smoothscale(source, (display_width, display_height))
                screen.blit(background, ((width - display_width) // 2, (height - display_height) // 2))
            else:
                # Luz filtrada pelas copas das árvores (cenário de fallback).
                sun = pygame.Surface((width, height), pygame.SRCALPHA)
                pygame.draw.polygon(sun, (255, 245, 170, 50), [(90, 0), (330, 0), (720, height), (470, height)])
                pygame.draw.polygon(sun, (255, 245, 170, 35), [(650, 0), (820, 0), (1120, height), (920, height)])
                screen.blit(sun, (0, 0))

                far_color = (42, 92, 68)
                for i in range(11):
                    x = i * 125 - 45
                    pygame.draw.rect(screen, far_color, (x, 180, 18, 470), border_radius=8)
                    pygame.draw.ellipse(screen, (55, 118, 78), (x - 48, 130, 115, 120))
                    pygame.draw.ellipse(screen, (67, 132, 86), (x - 35, 95, 92, 100))

                mid_trunk = (78, 55, 42)
                mid_bark = (112, 78, 50)
                for i in range(6):
                    x = i * 250 + 18
                    pygame.draw.rect(screen, mid_trunk, (x, 230, 34, 420), border_radius=12)
                    pygame.draw.line(screen, mid_bark, (x + 8, 260), (x + 8, 630), 5)
                    pygame.draw.line(screen, mid_bark, (x + 25, 280), (x + 25, 620), 3)
                    pygame.draw.ellipse(screen, (35, 98, 55), (x - 90, 150, 210, 150))
                    pygame.draw.ellipse(screen, (48, 119, 64), (x - 55, 95, 180, 145))
                    pygame.draw.ellipse(screen, (62, 138, 74), (x - 115, 70, 170, 130))

                for i in range(24):
                    x = (i * 113 + 41) % width
                    y = 110 + (i * 67) % 470
                    leaf = (145, 190, 92) if i % 3 else (205, 198, 105)
                    pygame.draw.ellipse(screen, leaf, (x, y, 7, 4))

                for i in range(14):
                    x = (i * 97 + 53) % width
                    y = 145 + (i * 43) % 390
                    pygame.draw.circle(screen, (255, 242, 165), (x, y), 2)

        for platform in self.platforms:
            if self.phase == "boss":
                if platform.bottom >= height:
                    soil = (28, 27, 34)
                    edge = (112, 78, 145)
                else:
                    soil = (48, 42, 58)
                    edge = (160, 105, 188)
            else:
                if platform.bottom >= height:
                    soil = (31, 48, 82)
                    edge = (18, 213, 224)
                else:
                    soil = (38, 66, 112)
                    edge = (83, 196, 218)

            pygame.draw.rect(screen, soil, platform, border_radius=4)
            pygame.draw.line(screen, edge, platform.topleft, platform.topright, 5)

            if self.phase == "initial":
                for x in range(platform.left + 12, platform.right, 24):
                    pygame.draw.line(screen, (30, 106, 145), (x, platform.top), (x - 4, platform.top - 8), 2)
                    pygame.draw.line(screen, (74, 220, 224), (x + 7, platform.top), (x + 12, platform.top - 7), 2)
                for x in range(platform.left + 18, platform.right, 38):
                    pygame.draw.circle(screen, (20, 33, 58), (x, platform.top + 12), 3)
            else:
                for x in range(platform.left + 18, platform.right, 38):
                    pygame.draw.line(screen, (22, 20, 28), (x, platform.top + 4), (x + 14, platform.top + 16), 2)
                for x in range(platform.left + 12, platform.right, 42):
                    pygame.draw.circle(screen, (92, 64, 112), (x, platform.top + 11), 2)

        if self.phase == "initial" and self.initial_door:
            door_color = (84, 55, 35) if door_unlocked else (99, 71, 47)
            pygame.draw.rect(screen, door_color, self.initial_door, border_radius=10)
            pygame.draw.rect(screen, (170, 125, 70), self.initial_door, 5, border_radius=10)
            pygame.draw.rect(screen, (48, 36, 28), (self.initial_door.left + 18, self.initial_door.top + 18, 34, 112), border_radius=7)
            pygame.draw.circle(screen, (255, 210, 100), (self.initial_door.right - 18, self.initial_door.centery), 6)
