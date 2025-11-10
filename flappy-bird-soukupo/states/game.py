import random
import pygame as pg
from settings import WIDTH, HEIGHT, GROUND_H, GRAVITY, FLAP_VELOCITY, PIPE_SPEED, PIPE_GAP, PIPE_SPAWN_EVERY, GREEN, BLUE, BROWN, WHITE
from db import save_score

PLAY_AREA_H = HEIGHT - GROUND_H

class Bird:
    def __init__(self):
        self.x = WIDTH // 4
        self.y = PLAY_AREA_H // 2
        self.vy = 0.0
        self.w, self.h = 34, 24
        self.alive = True

    @property
    def rect(self):
        return pg.Rect(int(self.x - self.w/2), int(self.y - self.h/2), self.w, self.h)

    def flap(self):
        self.vy = FLAP_VELOCITY

    def update(self, dt):
        self.vy += GRAVITY * dt
        self.y += self.vy * dt
        if self.y < self.h/2:
            self.y = self.h/2
            self.vy = 0

class PipePair:
    def __init__(self):
        self.x = WIDTH + 40
        center = random.randint(120, PLAY_AREA_H - 120)
        self.top_rect = pg.Rect(self.x, 0, 60, center - PIPE_GAP//2)
        self.bot_rect = pg.Rect(self.x, center + PIPE_GAP//2, 60, PLAY_AREA_H - (center + PIPE_GAP//2))
        self.scored = False

    def update(self, dt):
        dx = int(PIPE_SPEED * dt)
        self.top_rect.x -= dx
        self.bot_rect.x -= dx

    def offscreen(self):
        return self.top_rect.right < 0

    def collides(self, rect: pg.Rect) -> bool:
        return self.top_rect.colliderect(rect) or self.bot_rect.colliderect(rect)

class Game:
    def __init__(self, app):
        self.app = app
        self.font = pg.font.SysFont("arial", 24)
        self.big = pg.font.SysFont("arial", 48)
        self.reset()

    def reset(self):
        self.bird = Bird()
        self.pipes = []
        self.spawn_timer = 0.0
        self.score = 0
        self.started = False

    def handle_event(self, event):
        if event.type == pg.KEYDOWN:
            if event.key in (pg.K_SPACE, pg.K_UP, pg.K_w):
                self.bird.flap()
                self.started = True
            elif event.key == pg.K_ESCAPE:
                self.app.change_state("MENU")
        elif event.type == pg.MOUSEBUTTONDOWN and event.button == 1:
            self.bird.flap()
            self.started = True

    def update(self, dt):
        if not self.started:
            return

        self.spawn_timer += dt
        if self.spawn_timer >= PIPE_SPAWN_EVERY:
            self.spawn_timer = 0.0
            self.pipes.append(PipePair())

        self.bird.update(dt)

        for p in self.pipes:
            p.update(dt)

        self.pipes = [p for p in self.pipes if not p.offscreen()]

        for p in self.pipes:
            if p.collides(self.bird.rect):
                return self._die()

        if self.bird.y + self.bird.h/2 >= PLAY_AREA_H:
            return self._die()

        for p in self.pipes:
            if not p.scored and p.top_rect.right < self.bird.x:
                p.scored = True
                self.score += 1

    def _die(self):
        save_score("Player", self.score)
        self.app.context["score"] = self.score
        self.app.change_state("GAMEOVER")

    def draw(self, screen):
        screen.fill(BLUE)
        for p in self.pipes:
            pg.draw.rect(screen, GREEN, p.top_rect)
            pg.draw.rect(screen, GREEN, p.bot_rect)
        pg.draw.rect(screen, BROWN, pg.Rect(0, PLAY_AREA_H, WIDTH, GROUND_H))
        pg.draw.rect(screen, WHITE, self.bird.rect)

        score_surf = self.big.render(str(self.score), True, WHITE)
        screen.blit(score_surf, score_surf.get_rect(center=(WIDTH//2, 60)))

        if not self.started:
            hint = self.font.render("SPACE / klik – start a skok", True, WHITE)
            screen.blit(hint, hint.get_rect(center=(WIDTH//2, HEIGHT//2)))
