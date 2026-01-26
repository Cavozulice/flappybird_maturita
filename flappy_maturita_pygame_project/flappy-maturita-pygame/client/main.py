\
import math
import os
import sys
import time
from dataclasses import dataclass
from typing import List

import pygame
import requests

WIDTH, HEIGHT = 420, 640
GROUND_H = 70
FPS = 60
API_BASE = "http://127.0.0.1:5000"

DIFF = {
    "easy":   {"label": "Easy",   "gap": 230 ,"speed": 2.35, "spacing": 300, "gravity": 0.36, "flap": -6.7},
    "normal": {"label": "Normal", "gap": 180, "speed": 2.70, "spacing": 270, "gravity": 0.40, "flap": -7.2},
    "hard":   {"label": "Hard",   "gap": 142, "speed": 3.10, "spacing": 212, "gravity": 0.44, "flap": -7.6},
    "insane": {"label": "Insane", "gap": 124, "speed": 3.55, "spacing": 212, "gravity": 0.48, "flap": -7.9},
}

def clamp(v, a, b):
    return max(a, min(b, v))

def lerp(a, b, t):
    return a + (b - a) * t

def circle_rect_collide(cx, cy, cr, rx, ry, rw, rh) -> bool:
    closest_x = clamp(cx, rx, rx + rw)
    closest_y = clamp(cy, ry, ry + rh)
    dx = cx - closest_x
    dy = cy - closest_y
    return (dx * dx + dy * dy) < (cr * cr)

def try_get_json(url, timeout=0.6):
    try:
        r = requests.get(url, timeout=timeout)
        if r.ok:
            return r.json()
    except Exception:
        return None
    return None

def post_json(url, payload, timeout=1.2):
    r = requests.post(url, json=payload, timeout=timeout)
    r.raise_for_status()
    return r.json()

@dataclass
class Pipe:
    x: float
    gap_y: float
    passed: bool = False

@dataclass
class Particle:
    x: float
    y: float
    vx: float
    vy: float
    life: float

@dataclass
class Cloud:
    x: float
    y: float
    s: float
    v: float

class Button:
    def __init__(self, rect: pygame.Rect, text: str):
        self.rect = rect
        self.text = text

    def hit(self, pos):
        return self.rect.collidepoint(pos)

    def draw(self, surf, font, active=False):
        bg = (0, 0, 0, 70) if not active else (0, 180, 160, 90)
        border = (255, 255, 255, 35) if not active else (0, 255, 213, 90)
        pygame.draw.rect(surf, bg, self.rect, border_radius=14)
        pygame.draw.rect(surf, border, self.rect, width=2, border_radius=14)
        t = font.render(self.text, True, (233, 240, 255))
        surf.blit(t, t.get_rect(center=self.rect.center))

def main():
    pygame.init()
    pygame.display.set_caption("Flappy Bird – Python (pygame) + DB")
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    clock = pygame.time.Clock()

    font_big = pygame.font.SysFont("Segoe UI", 22, bold=True)
    font = pygame.font.SysFont("Segoe UI", 16, bold=True)
    font_small = pygame.font.SysFont("Segoe UI", 13)

    best_path = os.path.join(os.path.dirname(__file__), "best.txt")
    name_path = os.path.join(os.path.dirname(__file__), "name.txt")
    best = 0
    player_name = ""
    try:
        if os.path.exists(best_path):
            best = int(open(best_path, "r", encoding="utf-8").read().strip() or "0")
    except Exception:
        best = 0
    try:
        if os.path.exists(name_path):
            player_name = open(name_path, "r", encoding="utf-8").read().strip()
    except Exception:
        player_name = ""

    state = "menu"  # menu | ready | playing | gameover | leaderboard
    difficulty = "normal"
    server_ok = False

    world_time = 0.0
    scroll = 0.0
    score = 0
    speed_mul = 1.0
    shake = 0.0

    bird_x = 140.0
    bird_y = 240.0
    bird_vy = 0.0
    bird_r = 16
    bird_rot = 0.0
    flap_cd = 0.0

    pipes: List[Pipe] = []
    particles: List[Particle] = []
    clouds: List[Cloud] = []

    typing_name = ""

    btn_start = Button(pygame.Rect(24, 470, 180, 46), "▶ Start")
    btn_lb = Button(pygame.Rect(216, 470, 180, 46), "🏆 Žebříček")
    btn_reset = Button(pygame.Rect(24, 524, 372, 42), "Reset best")
    diff_rects = {
        "easy": pygame.Rect(24, 290, 372, 36),
        "normal": pygame.Rect(24, 332, 372, 36),
        "hard": pygame.Rect(24, 374, 372, 36),
        "insane": pygame.Rect(24, 416, 372, 36),
    }

    lb_items = []
    lb_note = ""

    def save_best():
        try:
            with open(best_path, "w", encoding="utf-8") as f:
                f.write(str(best))
        except Exception:
            pass

    def save_name():
        try:
            with open(name_path, "w", encoding="utf-8") as f:
                f.write(player_name)
        except Exception:
            pass

    def make_clouds():
        import random
        arr = []
        for _ in range(8):
            arr.append(Cloud(
                x=random.random() * WIDTH,
                y=40 + random.random() * 220,
                s=0.6 + random.random() * 1.2,
                v=0.25 + random.random() * 0.45
            ))
        return arr

    def spawn_pipe(x):
        import random
        cfg = DIFF[difficulty]
        margin = 90
        gap_y = margin + random.random() * (HEIGHT - GROUND_H - margin * 2)
        pipes.append(Pipe(x=x, gap_y=gap_y))

    def reset_game():
        nonlocal world_time, scroll, score, speed_mul, shake
        nonlocal bird_x, bird_y, bird_vy, bird_rot, flap_cd
        nonlocal pipes, particles, clouds, typing_name

        world_time = 0.0
        scroll = 0.0
        score = 0
        speed_mul = 1.0
        shake = 0.0

        bird_x = 140.0
        bird_y = 240.0
        bird_vy = 0.0
        bird_rot = 0.0
        flap_cd = 0.0

        pipes = []
        particles = []
        clouds = make_clouds()

        cfg = DIFF[difficulty]
        spawn_pipe(WIDTH + 120)
        spawn_pipe(WIDTH + 120 + cfg["spacing"])
        spawn_pipe(WIDTH + 120 + cfg["spacing"] * 2)

        typing_name = ""

    def flap():
        nonlocal bird_vy, flap_cd
        if state not in ("playing", "ready"):
            return
        if flap_cd > 0:
            return
        cfg = DIFF[difficulty]
        bird_vy = cfg["flap"]
        flap_cd = 0.08

        import random
        for _ in range(10):
            particles.append(Particle(
                x=bird_x - 10,
                y=bird_y + (random.random() * 10 - 5),
                vx=-(1.2 + random.random() * 1.6),
                vy=(random.random() * 1.8 - 0.9),
                life=0.45 + random.random() * 0.25
            ))

    def start_game():
        nonlocal state
        state = "playing"
        flap()

    def do_game_over():
        nonlocal state, shake, best, typing_name
        state = "gameover"
        shake = 10.0
        typing_name = player_name or ""

        if score > best:
            best = score
            save_best()

        import random
        for _ in range(40):
            particles.append(Particle(
                x=bird_x,
                y=bird_y,
                vx=(random.random() * 3 - 1.5),
                vy=(random.random() * 3 - 1.5),
                life=0.6 + random.random() * 0.4
            ))

    def collide() -> bool:
        cfg = DIFF[difficulty]
        pipe_w = 70
        ground_y = HEIGHT - GROUND_H

        if bird_y + bird_r > ground_y or bird_y - bird_r < 0:
            return True

        for p in pipes:
            top_h = p.gap_y - cfg["gap"] / 2
            bottom_y = p.gap_y + cfg["gap"] / 2

            if circle_rect_collide(bird_x, bird_y, bird_r, p.x, 0, pipe_w, top_h):
                return True
            if circle_rect_collide(bird_x, bird_y, bird_r, p.x, bottom_y, pipe_w, ground_y - bottom_y):
                return True
        return False

    def refresh_leaderboard(diff):
        nonlocal lb_items, lb_note
        lb_items = []
        lb_note = "Načítám…"
        j = try_get_json(f"{API_BASE}/api/scores?difficulty={diff}&limit=10", timeout=0.8)
        if not j:
            lb_note = "Server/DB nedostupné. Spusť nejdřív: python server/app.py"
            return
        items = j.get("items", []) or []
        lb_items = items
        lb_note = f"{DIFF[diff]['label']} — top {len(items)}" if items else "Zatím žádné záznamy."

    reset_game()
    jh = try_get_json(f"{API_BASE}/api/health", timeout=0.6)
    server_ok = bool(jh and jh.get("ok"))

    def draw_background(surf):
        for y in range(HEIGHT):
            t = y / HEIGHT
            r = int(7 + (6 * (1 - t)))
            g = int(26 + (25 * t))
            b = int(43 + (40 * t))
            pygame.draw.line(surf, (r, g, b), (0, y), (WIDTH, y))

        for i in range(60):
            x = int((i * 97 + int(scroll * 0.2)) % WIDTH)
            y = int((i * 53) % int(HEIGHT * 0.6))
            surf.set_at((x, y), (255, 255, 255))

        for c in clouds:
            x = (c.x - scroll * c.v * 0.35) % (WIDTH + 180) - 90
            y = c.y
            draw_cloud(surf, x, y, c.s)

        hill = pygame.Surface((WIDTH, 160), pygame.SRCALPHA)
        pts = [(0, 90)]
        for x in range(0, WIDTH + 1, 40):
            yy = 90 + math.sin((x + scroll * 0.5) * 0.02) * 14
            pts.append((x, yy))
        pts += [(WIDTH, 160), (0, 160)]
        pygame.draw.polygon(hill, (0, 255, 213, 55), pts)
        surf.blit(hill, (0, HEIGHT - 160))

        ground_y = HEIGHT - GROUND_H
        pygame.draw.rect(surf, (255, 204, 0, 30), (0, ground_y, WIDTH, GROUND_H))
        stripe = pygame.Surface((WIDTH, GROUND_H), pygame.SRCALPHA)
        for i in range(12):
            xx = int(i * 70 - (scroll * 1.6) % 70)
            pygame.draw.rect(stripe, (255, 255, 255, 55), (xx, 18, 40, 6), border_radius=6)
        surf.blit(stripe, (0, ground_y))

    def draw_cloud(surf, x, y, s):
        cloud = pygame.Surface((200, 80), pygame.SRCALPHA)
        col = (255, 255, 255, 36)
        pygame.draw.ellipse(cloud, col, (60, 22, 84, 32))
        pygame.draw.ellipse(cloud, col, (30, 30, 58, 30))
        pygame.draw.ellipse(cloud, col, (118, 30, 62, 30))
        cloud = pygame.transform.smoothscale(cloud, (int(200 * s), int(80 * s)))
        surf.blit(cloud, (int(x), int(y)))

    def draw_pipes(surf):
        cfg = DIFF[difficulty]
        pipe_w = 70
        ground_y = HEIGHT - GROUND_H
        for p in pipes:
            x = int(p.x)
            top_h = int(p.gap_y - cfg["gap"] / 2)
            bottom_y = int(p.gap_y + cfg["gap"] / 2)

            shadow = pygame.Surface((pipe_w + 12, HEIGHT), pygame.SRCALPHA)
            pygame.draw.rect(shadow, (0, 0, 0, 60), (6, 0, pipe_w, top_h), border_radius=12)
            pygame.draw.rect(shadow, (0, 0, 0, 60), (6, bottom_y, pipe_w, ground_y - bottom_y), border_radius=12)
            surf.blit(shadow, (x, 0))

            body = pygame.Surface((pipe_w + 12, HEIGHT), pygame.SRCALPHA)
            pygame.draw.rect(body, (0, 255, 213, 55), (6, 0, pipe_w, top_h), border_radius=12)
            pygame.draw.rect(body, (30, 108, 255, 45), (6, 0, pipe_w, top_h), border_radius=12)
            pygame.draw.rect(body, (0, 255, 213, 55), (6, bottom_y, pipe_w, ground_y - bottom_y), border_radius=12)
            pygame.draw.rect(body, (30, 108, 255, 45), (6, bottom_y, pipe_w, ground_y - bottom_y), border_radius=12)

            pygame.draw.rect(body, (255, 255, 255, 28), (0, top_h - 22, pipe_w + 12, 22), border_radius=12)
            pygame.draw.rect(body, (255, 255, 255, 28), (0, bottom_y, pipe_w + 12, 22), border_radius=12)

            pygame.draw.rect(body, (255, 255, 255, 40), (6, 0, pipe_w, top_h), width=1, border_radius=12)
            pygame.draw.rect(body, (255, 255, 255, 40), (6, bottom_y, pipe_w, ground_y - bottom_y), width=1, border_radius=12)

            surf.blit(body, (x - 6, 0))

    def draw_bird(surf):
        size = 64
        b = pygame.Surface((size, size), pygame.SRCALPHA)
        pygame.draw.ellipse(b, (0, 0, 0, 45), (20, 40, 28, 18))
        pygame.draw.ellipse(b, (255, 212, 106, 255), (16, 14, 32, 28))
        pygame.draw.ellipse(b, (255, 156, 58, 200), (16, 14, 32, 28))
        pygame.draw.ellipse(b, (255, 255, 255, 55), (18, 22, 26, 18))

        flap_phase = math.sin(world_time * 0.035)
        wing = pygame.Surface((30, 22), pygame.SRCALPHA)
        pygame.draw.ellipse(wing, (255, 255, 255, 40), (0, 0, 30, 22))
        wing = pygame.transform.rotozoom(wing, (-0.2 + flap_phase * 0.2) * 57.3, 1.0)
        b.blit(wing, (8, 22))

        pygame.draw.circle(b, (255, 255, 255), (42, 22), 6)
        pygame.draw.circle(b, (11, 18, 32), (44, 22), 3)
        pygame.draw.circle(b, (255, 255, 255, 220), (45, 20), 1)

        pygame.draw.polygon(b, (255, 61, 142), [(48, 28), (60, 32), (48, 35)])
        pygame.draw.polygon(b, (255, 255, 255, 60), [(48, 28), (57, 32), (48, 32)])
        pygame.draw.ellipse(b, (0, 0, 0, 45), (16, 14, 32, 28), width=2)

        rot_deg = -bird_rot * 57.3
        br = pygame.transform.rotozoom(b, rot_deg, 1.0)
        surf.blit(br, br.get_rect(center=(int(bird_x), int(bird_y))))

    def draw_particles(surf):
        part = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        for p in particles:
            pygame.draw.rect(part, (255, 255, 255, 70), (int(p.x), int(p.y), 2, 2))
        surf.blit(part, (0, 0))

    def draw_hud(surf):
        badge = pygame.Surface((160, 46), pygame.SRCALPHA)
        pygame.draw.rect(badge, (0, 0, 0, 80), (0, 0, 160, 46), border_radius=12)
        pygame.draw.rect(badge, (255, 255, 255, 40), (0, 0, 160, 46), width=1, border_radius=12)
        t = font.render(f"Skóre: {score}", True, (233, 240, 255))
        badge.blit(t, (12, 14))
        surf.blit(badge, (14, 14))

        info = font_small.render(f"{DIFF[difficulty]['label']}  |  speed {speed_mul:.2f}×", True, (233, 240, 255, 200))
        surf.blit(info, (14, 62))

        status = "DB: připojeno" if server_ok else "DB: nedostupné"
        st = font_small.render(status, True, (233, 240, 255, 150))
        surf.blit(st, (WIDTH - st.get_width() - 14, 18))

    def draw_overlay_box(surf, title, lines):
        box = pygame.Surface((360, 220), pygame.SRCALPHA)
        pygame.draw.rect(box, (0, 0, 0, 140), (0, 0, 360, 220), border_radius=16)
        pygame.draw.rect(box, (255, 255, 255, 45), (0, 0, 360, 220), width=1, border_radius=16)
        tt = font_big.render(title, True, (233, 240, 255))
        box.blit(tt, (18, 16))
        y = 58
        for ln in lines:
            tln = font_small.render(ln, True, (233, 240, 255, 200))
            box.blit(tln, (18, y))
            y += 20
        surf.blit(box, box.get_rect(center=(WIDTH // 2, HEIGHT // 2)))

    def draw_menu(surf):
        title = font_big.render("Flappy Bird", True, (233, 240, 255))
        surf.blit(title, (24, 26))
        sub = font_small.render("maturitní projekt – Python hra + web + DB", True, (233, 240, 255, 160))
        surf.blit(sub, (24, 54))

        btxt = font.render(f"Lokální best: {best}", True, (233, 240, 255))
        surf.blit(btxt, (24, 86))

        lab = font.render("Vyber obtížnost:", True, (233, 240, 255, 210))
        surf.blit(lab, (24, 258))
        for key, r in diff_rects.items():
            active = (key == difficulty)
            bg = (0, 0, 0, 80) if not active else (0, 255, 213, 60)
            pygame.draw.rect(surf, bg, r, border_radius=14)
            pygame.draw.rect(surf, (255, 255, 255, 35) if not active else (0, 255, 213, 110),
                             r, width=2, border_radius=14)
            t = font.render(
                DIFF[key]["label"],
                True, (233, 240, 255)
            )
            surf.blit(t, (r.x + 12, r.y + 9))

        btn_start.draw(surf, font, active=True)
        btn_lb.draw(surf, font, active=False)
        btn_reset.draw(surf, font, active=False)

        hint = font_small.render("Space/klik = skok | Enter = start | Esc = zpět", True, (233, 240, 255, 140))
        surf.blit(hint, (24, HEIGHT - 26))

    def draw_leaderboard(surf):
        title = font_big.render("Žebříček", True, (233, 240, 255))
        surf.blit(title, (24, 26))
        sub = font_small.render(f"Obtížnost: {DIFF[difficulty]['label']}  (R = refresh)", True, (233, 240, 255, 160))
        surf.blit(sub, (24, 54))
        note = font_small.render(lb_note, True, (233, 240, 255, 160))
        surf.blit(note, (24, 86))

        y = 118
        headers = ["#", "Jméno", "Skóre", "Datum"]
        colx = [24, 64, 210, 290]
        for i, h in enumerate(headers):
            surf.blit(font_small.render(h, True, (233, 240, 255, 140)), (colx[i], y))
        y += 18
        pygame.draw.line(surf, (255, 255, 255, 30), (24, y), (WIDTH - 24, y), 1)
        y += 10

        for idx, it in enumerate(lb_items[:10], start=1):
            surf.blit(font_small.render(str(idx), True, (233, 240, 255, 140)), (24, y))
            surf.blit(font.render(it.get("name","")[:20], True, (233, 240, 255)), (64, y - 2))
            surf.blit(font.render(str(it.get("score", 0)), True, (233, 240, 255)), (210, y - 2))
            surf.blit(font_small.render(it.get("created_at","")[:16], True, (233, 240, 255, 140)), (290, y))
            y += 28
            if y > HEIGHT - 60:
                break

        hint = font_small.render("Esc = zpět do menu", True, (233, 240, 255, 140))
        surf.blit(hint, (24, HEIGHT - 26))

    last = time.perf_counter()
    running = True
    while running:
        now = time.perf_counter()
        dt = min(0.05, now - last)
        last = now
        world_time += dt

        if int(world_time) % 3 == 0 and abs((world_time % 3) - 0.0) < 0.02:
            jh = try_get_json(f"{API_BASE}/api/health", timeout=0.35)
            server_ok = bool(jh and jh.get("ok"))

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    if state in ("ready", "playing", "gameover", "leaderboard"):
                        state = "menu"
                    else:
                        running = False

                if state == "menu":
                    if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                        state = "ready"
                        reset_game()
                    if event.key == pygame.K_r:
                        best = 0
                        save_best()

                elif state == "leaderboard":
                    if event.key == pygame.K_r:
                        refresh_leaderboard(difficulty)

                elif state == "ready":
                    if event.key == pygame.K_SPACE:
                        start_game()

                elif state == "playing":
                    if event.key == pygame.K_SPACE:
                        flap()

                elif state == "gameover":
                    if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                        nm = typing_name.strip()
                        if nm and server_ok:
                            try:
                                post_json(f"{API_BASE}/api/scores", {"name": nm[:20], "difficulty": difficulty, "score": score})
                                player_name = nm[:20]
                                save_name()
                            except Exception:
                                pass
                        state = "menu"
                    elif event.key == pygame.K_BACKSPACE:
                        typing_name = typing_name[:-1]
                    else:
                        ch = event.unicode
                        if ch and ch.isprintable() and len(typing_name) < 20:
                            typing_name += ch

            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                mx, my = event.pos
                if state == "menu":
                    for k, r in diff_rects.items():
                        if r.collidepoint((mx, my)):
                            difficulty = k
                    if btn_start.hit((mx, my)):
                        state = "ready"
                        reset_game()
                    if btn_lb.hit((mx, my)):
                        state = "leaderboard"
                        refresh_leaderboard(difficulty)
                    if btn_reset.hit((mx, my)):
                        best = 0
                        save_best()
                elif state == "ready":
                    start_game()
                elif state == "playing":
                    flap()

        cfg = DIFF[difficulty]

        if state == "ready":
            bird_y = 240 + math.sin(world_time * 6) * 8
            bird_rot = math.sin(world_time * 4) * 0.05

        if state == "playing":
            speed_mul = 1.0 + min(0.35, score * 0.01)
            speed = cfg["speed"] * speed_mul

            flap_cd = max(0.0, flap_cd - dt)

            bird_vy += cfg["gravity"] * (dt * 60)
            bird_y += bird_vy * (dt * 60)

            target_rot = clamp(bird_vy * 0.06, -0.55, 1.0)
            bird_rot = lerp(bird_rot, target_rot, 0.18)

            for p in pipes:
                p.x -= speed * (dt * 60)
                if not p.passed and p.x + 70 < bird_x:
                    p.passed = True
                    score += 1

            if pipes and pipes[0].x < -120:
                pipes.pop(0)
                last_x = pipes[-1].x if pipes else WIDTH
                spawn_pipe(last_x + cfg["spacing"])

            for prt in particles:
                prt.x += prt.vx * (dt * 60)
                prt.y += prt.vy * (dt * 60)
                prt.life -= dt
            particles = [p for p in particles if p.life > 0]

            scroll += speed * (dt * 60)

            if collide():
                do_game_over()

        if shake > 0:
            shake *= 0.88

        frame = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        draw_background(frame)
        draw_pipes(frame)
        draw_particles(frame)
        draw_bird(frame)
        draw_hud(frame)

        if state == "menu":
            draw_menu(frame)
        elif state == "leaderboard":
            draw_leaderboard(frame)
        elif state == "ready":
            draw_overlay_box(frame, "Připrav se!", [
                "Stiskni Space nebo klikni pro start.",
                f"Obtížnost: {DIFF[difficulty]['label']}",
            ])
        elif state == "gameover":
            lines = [
                f"Skóre: {score}  |  Best: {best}",
                "Napiš jméno a Enter = uložit do DB",
                "(pokud DB neběží, uloží se jen lokální best)",
                "",
                f"> {typing_name}"
            ]
            draw_overlay_box(frame, "Game Over", lines)

        if shake > 0.2:
            ox = int((math.sin(world_time * 40) * 0.5) * shake)
            oy = int((math.cos(world_time * 44) * 0.5) * shake)
        else:
            ox, oy = 0, 0

        screen.fill((0, 0, 0))
        screen.blit(frame, (ox, oy))
        pygame.display.flip()
        clock.tick(FPS)

    pygame.quit()
    sys.exit(0)

if __name__ == "__main__":
    main()
