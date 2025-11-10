import pygame as pg
from settings import WIDTH, HEIGHT, WHITE, GRAY, ACCENT
from db import get_top_scores

class Menu:
    def __init__(self, app):
        self.app = app
        self.font = pg.font.SysFont("arial", 36)
        self.small = pg.font.SysFont("arial", 22)
        self.items = ["Play", "High Scores", "Quit"]
        self.selected = 0

    def handle_event(self, event):
        if event.type == pg.KEYDOWN:
            if event.key in (pg.K_UP, pg.K_w):
                self.selected = (self.selected - 1) % len(self.items)
            elif event.key in (pg.K_DOWN, pg.K_s):
                self.selected = (self.selected + 1) % len(self.items)
            elif event.key in (pg.K_RETURN, pg.K_SPACE):
                self.activate()
        elif event.type == pg.MOUSEBUTTONDOWN and event.button == 1:
            self.activate()

    def activate(self):
        item = self.items[self.selected]
        if item == "Play":
            self.app.change_state("GAME")
        elif item == "High Scores":
            self.app.change_state("HIGHSCORES")
        elif item == "Quit":
            self.app.running = False

    def update(self, dt):
        mx, my = pg.mouse.get_pos()
        for i, rect in enumerate(self._item_rects()):
            if rect.collidepoint(mx, my):
                self.selected = i

    def draw(self, screen):
        screen.fill(GRAY)
        title = self.font.render("Flappy Bird", True, WHITE)
        screen.blit(title, title.get_rect(center=(WIDTH//2, 120)))

        for i, text in enumerate(self.items):
            color = ACCENT if i == self.selected else WHITE
            surf = self.font.render(text, True, color)
            rect = surf.get_rect(center=(WIDTH//2, 240 + i*60))
            screen.blit(surf, rect)

        hint = self.small.render("↑/↓ + Enter nebo myš", True, WHITE)
        screen.blit(hint, hint.get_rect(center=(WIDTH//2, HEIGHT-40)))

    def _item_rects(self):
        rects = []
        for i in range(len(self.items)):
            rects.append(pg.Rect(WIDTH//2-120, 220 + i*60, 240, 44))
        return rects

class HighScores:
    def __init__(self, app):
        self.app = app
        self.font = pg.font.SysFont("consolas", 24)
        self.small = pg.font.SysFont("arial", 18)
        self.data = []

    def handle_event(self, event):
        if event.type == pg.KEYDOWN and event.key in (pg.K_ESCAPE, pg.K_BACKSPACE, pg.K_RETURN):
            self.app.change_state("MENU")

    def update(self, dt):
        self.data = get_top_scores(10)

    def draw(self, screen):
        screen.fill(GRAY)
        title = self.font.render("TOP SCORES", True, WHITE)
        screen.blit(title, title.get_rect(center=(WIDTH//2, 80)))
        y = 140
        for i, (name, val, ts) in enumerate(self.data, start=1):
            line = f"{i:>2}. {name:<12} {val:>5}"
            surf = self.font.render(line, True, WHITE)
            screen.blit(surf, (WIDTH//2-150, y))
            y += 32
        back = self.small.render("Esc/Enter – zpět", True, WHITE)
        screen.blit(back, back.get_rect(center=(WIDTH//2, HEIGHT-40)))
