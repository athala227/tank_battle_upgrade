import random
import sys
import pygame

from config import (
    WIDTH,
    HEIGHT,
    FPS,
    TITLE,
    HUD_HEIGHT,
    BOTTOM_INFO_HEIGHT,
    ARENA_TOP,
    ARENA_BOTTOM,
    WHITE,
    BLACK,
    BLUE,
    RED,
    GRAY,
    LIGHT_GRAY,
    YELLOW,
    ORANGE,
    GREEN,
)
from entities import (
    PlayerTank,
    BotTank,
    ExplosionParticle,
    ArenaObstacle,
    SupplyCrate,
)
from utils import circle_rect_collision


class Game:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption(TITLE)
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("Arial", 24, bold=True)
        self.small_font = pygame.font.SysFont("Arial", 18, bold=True)
        self.reset()

    def build_map(self):
        layouts = [
            [
                (310, 170, 180, 24),
                (310, 406, 180, 24),
                (380, 250, 40, 100),
            ],
            [
                (210, 240, 120, 24),
                (470, 240, 120, 24),
                (210, 340, 120, 24),
                (470, 340, 120, 24),
            ],
        ]
        chosen_layout = random.choice(layouts)
        return [ArenaObstacle(*data) for data in chosen_layout]

    def reset(self):
        center_y = (ARENA_TOP + ARENA_BOTTOM) // 2
        self.player = PlayerTank(100, center_y, BLUE)
        self.bot = BotTank(WIDTH - 100, center_y, RED)
        self.game_over = False
        self.winner = ""
        self.particles = []
        self.obstacles = self.build_map()
        self.supply_crate = None
        self.crate_timer = 0

    def create_explosion(self, x, y, count=18):
        colors = [YELLOW, ORANGE, RED, WHITE]
        for _ in range(count):
            self.particles.append(ExplosionParticle(x, y, random.choice(colors)))

    def spawn_supply_crate(self):
        if self.supply_crate is not None:
            return

        candidates = [
            (WIDTH // 2, (ARENA_TOP + ARENA_BOTTOM) // 2),
            (WIDTH // 2, ARENA_TOP + 130),
            (WIDTH // 2, ARENA_BOTTOM - 90),
        ]
        random.shuffle(candidates)
        for x, y in candidates:
            candidate = SupplyCrate(x, y, random.choice(["repair", "rapid_fire"]))
            if not any(candidate.rect.colliderect(obstacle.rect.inflate(20, 20)) for obstacle in self.obstacles):
                self.supply_crate = candidate
                return

    def handle_bullets(self, shooter, target):
        for bullet in shooter.bullets[:]:
            bullet.update()

            hit_obstacle = False
            for obstacle in self.obstacles:
                if circle_rect_collision(bullet.x, bullet.y, bullet.radius, obstacle.rect):
                    self.create_explosion(bullet.x, bullet.y, 5)
                    shooter.bullets.remove(bullet)
                    hit_obstacle = True
                    break
            if hit_obstacle:
                continue

            if circle_rect_collision(bullet.x, bullet.y, bullet.radius, target.get_rect()):
                target.take_damage(bullet.damage)
                self.create_explosion(bullet.x, bullet.y, 8)
                shooter.bullets.remove(bullet)
                continue

            if not bullet.alive and bullet in shooter.bullets:
                shooter.bullets.remove(bullet)

    def handle_supply_pickup(self):
        if self.supply_crate is None:
            return

        for tank in (self.player, self.bot):
            if tank.get_rect().colliderect(self.supply_crate.rect):
                self.supply_crate.apply_to(tank)
                self.create_explosion(self.supply_crate.x, self.supply_crate.y, 10)
                self.supply_crate = None
                self.crate_timer = 0
                return

    def update_particles(self):
        for particle in self.particles[:]:
            particle.update()
            if not particle.alive:
                self.particles.remove(particle)

    def update(self):
        self.update_particles()
        if self.game_over:
            return

        self.crate_timer += 1
        if self.crate_timer >= FPS * 8 and self.supply_crate is None:
            self.spawn_supply_crate()
            self.crate_timer = 0

        keys = pygame.key.get_pressed()
        self.player.handle_input(keys, self.obstacles)
        self.bot.update_ai(self.player, self.obstacles, self.player.bullets)

        self.player.update_cooldown()
        self.bot.update_cooldown()

        self.handle_bullets(self.player, self.bot)
        self.handle_bullets(self.bot, self.player)
        self.handle_supply_pickup()

        if self.player.hp <= 0:
            self.player.alive = False
            self.game_over = True
            self.winner = "BOT MENANG!"
            self.create_explosion(self.player.x, self.player.y, 30)
        elif self.bot.hp <= 0:
            self.bot.alive = False
            self.game_over = True
            self.winner = "KAMU MENANG!"
            self.create_explosion(self.bot.x, self.bot.y, 30)

    def draw_background(self):
        self.screen.fill(GRAY)
        for x in range(0, WIDTH, 50):
            pygame.draw.line(self.screen, (90, 90, 90), (x, ARENA_TOP), (x, ARENA_BOTTOM))
        for y in range(ARENA_TOP, ARENA_BOTTOM + 1, 50):
            pygame.draw.line(self.screen, (90, 90, 90), (0, y), (WIDTH, y))

        pygame.draw.rect(self.screen, (120, 120, 120), (0, 0, WIDTH, HUD_HEIGHT))
        pygame.draw.line(self.screen, LIGHT_GRAY, (0, HUD_HEIGHT), (WIDTH, HUD_HEIGHT), 2)

        title_surface = self.small_font.render(TITLE, True, WHITE)
        control_surface = self.small_font.render(
            "LEFT/RIGHT: Putar | W/S: Maju-Mundur | SPACE: Tembak | R: Restart",
            True,
            WHITE,
        )
        self.screen.blit(title_surface, (15, 10))
        self.screen.blit(control_surface, (180, 10))

        pygame.draw.rect(self.screen, (110, 110, 110), (0, ARENA_BOTTOM, WIDTH, BOTTOM_INFO_HEIGHT))
        pygame.draw.line(self.screen, LIGHT_GRAY, (0, ARENA_BOTTOM), (WIDTH, ARENA_BOTTOM), 2)

    def draw_hud(self):
        player_text = self.small_font.render(f"PLAYER HP: {self.player.hp}", True, WHITE)
        bot_text = self.small_font.render(f"BOT HP: {self.bot.hp}", True, WHITE)
        info_text = self.small_font.render("Crate: + = Heal | R = Rapid Fire", True, WHITE)
        self.screen.blit(player_text, (20, HEIGHT - 28))
        self.screen.blit(bot_text, (WIDTH - 150, HEIGHT - 28))
        self.screen.blit(info_text, (WIDTH // 2 - 120, HEIGHT - 28))

    def draw(self):
        self.draw_background()

        for obstacle in self.obstacles:
            obstacle.draw(self.screen)

        if self.supply_crate is not None:
            self.supply_crate.draw(self.screen)

        if self.player.alive:
            self.player.draw(self.screen)
        if self.bot.alive:
            self.bot.draw(self.screen)

        for bullet in self.player.bullets + self.bot.bullets:
            bullet.draw(self.screen)

        for particle in self.particles:
            particle.draw(self.screen)

        self.draw_hud()

        if self.game_over:
            txt = self.font.render(f"{self.winner} - Tekan R untuk main lagi", True, WHITE)
            txt_rect = txt.get_rect(center=(WIDTH // 2, HEIGHT // 2))
            box = txt_rect.inflate(30, 20)
            pygame.draw.rect(self.screen, BLACK, box, border_radius=10)
            pygame.draw.rect(self.screen, WHITE, box, 2, border_radius=10)
            self.screen.blit(txt, txt_rect)

        pygame.display.flip()

    def run(self):
        running = True
        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        running = False
                    elif event.key == pygame.K_r and self.game_over:
                        self.reset()

            self.update()
            self.draw()
            self.clock.tick(FPS)

        pygame.quit()
        sys.exit()
