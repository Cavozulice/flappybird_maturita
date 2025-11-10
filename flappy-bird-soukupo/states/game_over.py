import pygame as pg
from settings import GRAY, WHITE, WIDTH, HEIGHT

class GameOver:
    def __init__(self, app):
        self.app = app
        self.font = pg.font.SysFont("arial", 32)
        self.small = pg.font.SysFont("arial", 20)
        self.score = self.app.context.get("score", 0)

    def handle_event(self, event):
        if event.type == pg.KEYDOWN or event.type == pg.MOUSEBUTTONDOWN:
            self.app.change_state("MENU")

    def update(self, dt):
        pass

    def draw(self, screen):
        screen.fill(GRAY)
        t = self.font.render("GAME OVER", True, WHITE)
        screen.blit(t, t.get_rect(center=(WIDTH//2, 220)))
        s = self.font.render(f"Skóre: {self.score}", True, WHITE)
        screen.blit(s, s.get_rect(center=(WIDTH//2, 280)))
        b = self.small.render("Stiskni libovolnou klávesu – zpět do menu", True, WHITE)
        screen.blit(b, b.get_rect(center=(WIDTH//2, 340)))
