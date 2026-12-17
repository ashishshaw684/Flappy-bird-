"""Flappy Bird clone in Python using pygame.

Run:
    pip install pygame
    python flappy_bird.py

Controls: SPACE / UP / left mouse click to flap. ESC to quit.
"""
import json
import os
import random
import sys

import pygame

# ---------- Settings ----------
WIDTH, HEIGHT = 400, 600
FPS = 60
GROUND_H = 80
GRAVITY = 0.45
FLAP_STRENGTH = -7.5
PIPE_WIDTH = 70
PIPE_GAP = 160
PIPE_SPACING = 220          # horizontal distance between pipes
START_SPEED = 3.0
MAX_SPEED = 6.0
HIGHSCORE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "highscore.json")

# Colors
SKY = (112, 197, 206)
GREEN = (84, 186, 60)
DARK_GREEN = (56, 130, 40)
GROUND_COL = (222, 216, 149)
GROUND_TOP = (140, 200, 80)
YELLOW = (250, 220, 60)
ORANGE = (240, 140, 30)
WHITE = (255, 255, 255)
BLACK = (20, 20, 20)
RED = (220, 50, 50)


def load_highscore():
    try:
        with open(HIGHSCORE_FILE) as f:
            return int(json.load(f).get("highscore", 0))
    except (OSError, ValueError, json.JSONDecodeError):
        return 0


def save_highscore(score):
    try:
        with open(HIGHSCORE_FILE, "w") as f:
            json.dump({"highscore": score}, f)
    except OSError:
        pass


class Bird:
    RADIUS = 15

    def __init__(self):
        self.x = 90
        self.y = HEIGHT // 2
        self.vel = 0.0

    def flap(self):
        self.vel = FLAP_STRENGTH

    def update(self):
        self.vel += GRAVITY
        self.y += self.vel

    def rect(self):
        r = self.RADIUS - 2  # slightly forgiving hitbox
        return pygame.Rect(self.x - r, self.y - r, r * 2, r * 2)

    def draw(self, surf):
        # tilt effect: draw body, wing and beak depending on velocity
        tilt = max(-25, min(60, self.vel * 4))
        pygame.draw.circle(surf, YELLOW, (self.x, int(self.y)), self.RADIUS)
        pygame.draw.circle(surf, BLACK, (self.x, int(self.y)), self.RADIUS, 2)
        # wing
        wing_y = int(self.y + 3 - tilt * 0.1)
        pygame.draw.ellipse(surf, (240, 190, 40), (self.x - 12, wing_y, 14, 9))
        # eye
        pygame.draw.circle(surf, WHITE, (self.x + 6, int(self.y) - 5), 5)
        pygame.draw.circle(surf, BLACK, (self.x + 8, int(self.y) - 5), 2)
        # beak
        beak_y = int(self.y + tilt * 0.1)
        pygame.draw.polygon(
            surf, ORANGE,
            [(self.x + 12, beak_y - 2), (self.x + 24, beak_y + 3), (self.x + 12, beak_y + 8)],
        )


class Pipe:
    def __init__(self, x):
        self.x = x
        margin = 70
        self.gap_y = random.randint(margin + PIPE_GAP // 2, HEIGHT - GROUND_H - margin - PIPE_GAP // 2)
        self.passed = False

    def update(self, speed):
        self.x -= speed

    def rects(self):
        top = pygame.Rect(self.x, 0, PIPE_WIDTH, self.gap_y - PIPE_GAP // 2)
        bottom_y = self.gap_y + PIPE_GAP // 2
        bottom = pygame.Rect(self.x, bottom_y, PIPE_WIDTH, HEIGHT - GROUND_H - bottom_y)
        return top, bottom

    def draw(self, surf):
        top, bottom = self.rects()
        for rect, is_top in ((top, True), (bottom, False)):
            pygame.draw.rect(surf, GREEN, rect)
            pygame.draw.rect(surf, DARK_GREEN, rect, 3)
            # pipe cap
            cap_h = 24
            cap_y = rect.bottom - cap_h if is_top else rect.top
            cap = pygame.Rect(rect.x - 4, cap_y, PIPE_WIDTH + 8, cap_h)
            pygame.draw.rect(surf, GREEN, cap)
            pygame.draw.rect(surf, DARK_GREEN, cap, 3)

    def offscreen(self):
        return self.x + PIPE_WIDTH < -10


class Game:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("Flappy Bird")
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        self.clock = pygame.time.Clock()
        self.font_big = pygame.font.SysFont("arialblack", 48) or pygame.font.Font(None, 56)
        self.font_med = pygame.font.SysFont("arial", 26, bold=True)
        self.font_small = pygame.font.SysFont("arial", 18)
        self.highscore = load_highscore()
        self.ground_x = 0
        self.clouds = [[random.randint(0, WIDTH), random.randint(40, 300), random.randint(30, 60)] for _ in range(5)]
        self.reset()
        self.state = "start"  # start | playing | over

    def reset(self):
        self.bird = Bird()
        self.pipes = [Pipe(WIDTH + 100)]
        self.score = 0
        self.speed = START_SPEED
        self.new_record = False

    # ---------- Logic ----------
    def flap_or_advance(self):
        if self.state == "start":
            self.state = "playing"
            self.bird.flap()
        elif self.state == "playing":
            self.bird.flap()
        elif self.state == "over":
            self.reset()
            self.state = "start"

    def update(self):
        # scrolling background elements
        if self.state != "over":
            self.ground_x = (self.ground_x - self.speed) % 24
            for c in self.clouds:
                c[0] -= 0.3
                if c[0] < -80:
                    c[0] = WIDTH + 40
                    c[1] = random.randint(40, 300)

        if self.state == "start":
            # gentle idle bobbing
            self.bird.y = HEIGHT // 2 + pygame.time.get_ticks() % 1000 / 1000 * 0  # keep centered
            return

        if self.state != "playing":
            return

        self.bird.update()

        # spawn / move pipes
        for p in self.pipes:
            p.update(self.speed)
        if self.pipes[-1].x < WIDTH - PIPE_SPACING:
            self.pipes.append(Pipe(WIDTH + 20))
        self.pipes = [p for p in self.pipes if not p.offscreen()]

        # scoring + difficulty
        for p in self.pipes:
            if not p.passed and p.x + PIPE_WIDTH < self.bird.x:
                p.passed = True
                self.score += 1
                self.speed = min(MAX_SPEED, START_SPEED + self.score * 0.08)

        # collisions
        brect = self.bird.rect()
        hit = brect.top <= 0 or brect.bottom >= HEIGHT - GROUND_H
        for p in self.pipes:
            for r in p.rects():
                if brect.colliderect(r):
                    hit = True
        if hit:
            self.game_over()

    def game_over(self):
        self.state = "over"
        if self.score > self.highscore:
            self.highscore = self.score
            self.new_record = True
            save_highscore(self.highscore)

    # ---------- Drawing ----------
    def text(self, msg, font, color, center, outline=True):
        if outline:
            shadow = font.render(msg, True, BLACK)
            for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2)):
                self.screen.blit(shadow, shadow.get_rect(center=(center[0] + dx, center[1] + dy)))
        img = font.render(msg, True, color)
        self.screen.blit(img, img.get_rect(center=center))

    def draw(self):
        self.screen.fill(SKY)
        for x, y, w in self.clouds:
            pygame.draw.ellipse(self.screen, (235, 248, 250), (x, y, w * 2, w * 0.7))
            pygame.draw.ellipse(self.screen, (235, 248, 250), (x + w * 0.5, y - w * 0.3, w, w * 0.7))

        for p in self.pipes:
            p.draw(self.screen)

        # ground
        pygame.draw.rect(self.screen, GROUND_COL, (0, HEIGHT - GROUND_H, WIDTH, GROUND_H))
        pygame.draw.rect(self.screen, GROUND_TOP, (0, HEIGHT - GROUND_H, WIDTH, 14))
        for i in range(-1, WIDTH // 24 + 2):
            x = i * 24 + self.ground_x
            pygame.draw.polygon(
                self.screen, DARK_GREEN,
                [(x, HEIGHT - GROUND_H), (x + 12, HEIGHT - GROUND_H), (x + 4, HEIGHT - GROUND_H + 14)],
            )

        self.bird.draw(self.screen)

        if self.state == "start":
            self.text("FLAPPY BIRD", self.font_med, WHITE, (WIDTH // 2, 150))
            self.text("Tap / SPACE to start", self.font_med, WHITE, (WIDTH // 2, 350))
            self.text(f"Best: {self.highscore}", self.font_small, WHITE, (WIDTH // 2, 395))
        elif self.state == "playing":
            self.text(str(self.score), self.font_big, WHITE, (WIDTH // 2, 70))
        else:
            self.text(str(self.score), self.font_big, WHITE, (WIDTH // 2, 70))
            panel = pygame.Rect(0, 0, 280, 200)
            panel.center = (WIDTH // 2, HEIGHT // 2 - 20)
            pygame.draw.rect(self.screen, (250, 245, 215), panel, border_radius=14)
            pygame.draw.rect(self.screen, BLACK, panel, 3, border_radius=14)
            self.text("GAME OVER", self.font_med, RED, (WIDTH // 2, panel.top + 38), outline=False)
            self.text(f"Score: {self.score}", self.font_med, BLACK, (WIDTH // 2, panel.top + 85), outline=False)
            self.text(f"Best: {self.highscore}", self.font_med, BLACK, (WIDTH // 2, panel.top + 120), outline=False)
            if self.new_record:
                self.text("NEW RECORD!", self.font_small, RED, (WIDTH // 2, panel.top + 150), outline=False)
            self.text("Tap / SPACE to restart", self.font_small, BLACK, (WIDTH // 2, panel.bottom - 20), outline=False)

        pygame.display.flip()

    # ---------- Main loop ----------
    def run(self):
        while True:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        pygame.quit()
                        sys.exit()
                    if event.key in (pygame.K_SPACE, pygame.K_UP):
                        self.flap_or_advance()
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    self.flap_or_advance()
            self.update()
            self.draw()
            self.clock.tick(FPS)


if __name__ == "__main__":
    Game().run()
