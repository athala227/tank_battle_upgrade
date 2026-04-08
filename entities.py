import math
import random
import pygame

from config import (
    WIDTH,
    ARENA_TOP,
    ARENA_BOTTOM,
    WHITE,
    BLACK,
    YELLOW,
    ORANGE,
    CYAN,
    GREEN,
    RED,
    LIGHT_GRAY,
    TANK_SIZE,
    TANK_RADIUS,
    MAX_HP,
    CRATE_SIZE,
    STEEL,
    DARK_GREEN,
    PURPLE,
)
from utils import clamp, normalize_angle, circle_rect_collision, line_blocked_by_obstacles


class GameObject:
    def __init__(self, x, y, color):
        self.x = x
        self.y = y
        self.color = color
        self.alive = True

    def update(self):
        pass

    def draw(self, surface):
        pass


class Bullet(GameObject):
    def __init__(self, x, y, angle, color, speed=10, damage=10, radius=4):
        super().__init__(x, y, color)
        self.angle = angle
        self.speed = speed
        self.damage = damage
        self.radius = radius

    def update(self):
        self.x += math.cos(self.angle) * self.speed
        self.y += math.sin(self.angle) * self.speed
        if (
            self.x < -10
            or self.x > WIDTH + 10
            or self.y < ARENA_TOP - 10
            or self.y > ARENA_BOTTOM + 10
        ):
            self.alive = False

    def draw(self, surface):
        pygame.draw.circle(surface, self.color, (int(self.x), int(self.y)), self.radius)
        pygame.draw.circle(surface, WHITE, (int(self.x), int(self.y)), self.radius, 1)


class FastBullet(Bullet):
    def __init__(self, x, y, angle, color):
        super().__init__(x, y, angle, color, speed=11, damage=10, radius=4)


class ExplosionParticle(GameObject):
    def __init__(self, x, y, color):
        super().__init__(x, y, color)
        self.vx = random.uniform(-3.5, 3.5)
        self.vy = random.uniform(-3.5, 3.5)
        self.size = random.randint(2, 5)
        self.life = random.randint(18, 35)

    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.life -= 1
        if self.life <= 0:
            self.alive = False

    def draw(self, surface):
        if self.life > 0:
            pygame.draw.circle(surface, self.color, (int(self.x), int(self.y)), self.size)


class ArenaObstacle(GameObject):
    def __init__(self, x, y, width, height):
        super().__init__(x, y, STEEL)
        self.width = width
        self.height = height
        self.rect = pygame.Rect(x, y, width, height)

    def draw(self, surface):
        pygame.draw.rect(surface, self.color, self.rect, border_radius=6)
        inner = self.rect.inflate(-8, -8)
        pygame.draw.rect(surface, (100, 100, 110), inner, border_radius=4)
        pygame.draw.rect(surface, BLACK, self.rect, 2, border_radius=6)


class SupplyCrate(GameObject):
    def __init__(self, x, y, crate_type):
        color = GREEN if crate_type == "repair" else PURPLE
        super().__init__(x, y, color)
        self.crate_type = crate_type
        self.size = CRATE_SIZE
        self.rect = pygame.Rect(0, 0, self.size, self.size)
        self.rect.center = (x, y)

    def apply_to(self, tank):
        if self.crate_type == "repair":
            tank.hp = min(tank.max_hp, tank.hp + 20)
        else:
            tank.rapid_fire_timer = 360
        self.alive = False

    def draw(self, surface):
        pygame.draw.rect(surface, self.color, self.rect, border_radius=6)
        pygame.draw.rect(surface, WHITE, self.rect, 2, border_radius=6)
        label = "+" if self.crate_type == "repair" else "R"
        font = pygame.font.SysFont("Arial", 20, bold=True)
        text = font.render(label, True, WHITE)
        text_rect = text.get_rect(center=self.rect.center)
        surface.blit(text, text_rect)


class TankBase(GameObject):
    def __init__(self, x, y, color):
        super().__init__(x, y, color)
        self.angle = 0.0
        self.speed = 3.0
        self.hp = MAX_HP
        self.max_hp = MAX_HP
        self.cooldown = 0
        self.bullets = []
        self.body_size = TANK_SIZE
        self.radius = TANK_RADIUS
        self.last_dx = 0.0
        self.last_dy = 0.0
        self.rapid_fire_timer = 0

    def rotate(self, amount):
        self.angle += amount

    def get_rect(self):
        rect = pygame.Rect(0, 0, self.body_size, self.body_size)
        rect.center = (self.x, self.y)
        return rect

    def keep_in_bounds(self):
        margin_x = self.radius
        top_margin = ARENA_TOP + 40
        bottom_margin = ARENA_BOTTOM - self.radius
        self.x = clamp(self.x, margin_x, WIDTH - margin_x)
        self.y = clamp(self.y, top_margin, bottom_margin)

    def collides_with_obstacle(self, obstacles):
        rect = self.get_rect()
        return any(rect.colliderect(obstacle.rect) for obstacle in obstacles)

    def move_vector(self, dx, dy, obstacles):
        old_x, old_y = self.x, self.y

        self.x += dx
        self.keep_in_bounds()
        if self.collides_with_obstacle(obstacles):
            self.x = old_x

        self.y += dy
        self.keep_in_bounds()
        if self.collides_with_obstacle(obstacles):
            self.y = old_y

        self.last_dx = self.x - old_x
        self.last_dy = self.y - old_y

    def move(self, direction, obstacles):
        dx = math.cos(self.angle) * self.speed * direction
        dy = math.sin(self.angle) * self.speed * direction
        self.move_vector(dx, dy, obstacles)

    def strafe(self, direction, obstacles, factor=0.8):
        offset = self.angle + (math.pi / 2) * direction
        dx = math.cos(offset) * self.speed * factor
        dy = math.sin(offset) * self.speed * factor
        self.move_vector(dx, dy, obstacles)

    def update_cooldown(self):
        if self.cooldown > 0:
            self.cooldown -= 1
        if self.rapid_fire_timer > 0:
            self.rapid_fire_timer -= 1

    def take_damage(self, damage):
        self.hp -= damage
        if self.hp <= 0:
            self.hp = 0
            self.alive = False

    def current_cooldown_frames(self):
        return 12 if self.rapid_fire_timer > 0 else 20

    def shoot(self):
        if self.cooldown == 0:
            self.bullets.append(self.create_bullet())
            self.cooldown = self.current_cooldown_frames()

    def create_bullet(self):
        muzzle_x = self.x + math.cos(self.angle) * 28
        muzzle_y = self.y + math.sin(self.angle) * 28
        return Bullet(muzzle_x, muzzle_y, self.angle, YELLOW)

    def draw_hp_bar(self, surface, hp_color):
        bar_width = 42
        bar_x = self.x - bar_width / 2
        bar_y = self.y - 32
        pygame.draw.rect(surface, BLACK, (bar_x - 1, bar_y - 1, bar_width + 2, 8))
        pygame.draw.rect(surface, LIGHT_GRAY, (bar_x, bar_y, bar_width, 6))
        current_width = bar_width * (self.hp / self.max_hp)
        pygame.draw.rect(surface, hp_color, (bar_x, bar_y, current_width, 6))

    def draw(self, surface):
        rect = self.get_rect()
        pygame.draw.rect(surface, self.color, rect, border_radius=6)

        end_x = self.x + math.cos(self.angle) * 30
        end_y = self.y + math.sin(self.angle) * 30
        pygame.draw.line(surface, WHITE, (self.x, self.y), (end_x, end_y), 6)

        pygame.draw.rect(surface, BLACK, (self.x - 24, self.y - 15, 8, 30), border_radius=3)
        pygame.draw.rect(surface, BLACK, (self.x + 16, self.y - 15, 8, 30), border_radius=3)


class PlayerTank(TankBase):
    def __init__(self, x, y, color):
        super().__init__(x, y, color)
        self.speed = 3.2

    def handle_input(self, keys, obstacles):
        moved = False
        if keys[pygame.K_LEFT]:
            self.rotate(-0.05)
        if keys[pygame.K_RIGHT]:
            self.rotate(0.05)
        if keys[pygame.K_w]:
            self.move(1, obstacles)
            moved = True
        if keys[pygame.K_s]:
            self.move(-1, obstacles)
            moved = True
        if keys[pygame.K_SPACE]:
            self.shoot()
        if not moved:
            self.last_dx = 0.0
            self.last_dy = 0.0

    def draw(self, surface):
        super().draw(surface)
        pygame.draw.circle(surface, CYAN, (int(self.x), int(self.y)), 6)
        self.draw_hp_bar(surface, GREEN)


class BotTank(TankBase):
    def __init__(self, x, y, color):
        super().__init__(x, y, color)
        self.speed = 2.2
        self.ai_timer = 0
        self.strafe_direction = random.choice([-1, 1])

    def create_bullet(self):
        muzzle_x = self.x + math.cos(self.angle) * 28
        muzzle_y = self.y + math.sin(self.angle) * 28
        return FastBullet(muzzle_x, muzzle_y, self.angle, ORANGE)

    def should_dodge(self, incoming_bullets):
        for bullet in incoming_bullets:
            dx = self.x - bullet.x
            dy = self.y - bullet.y
            distance = math.hypot(dx, dy)
            if distance > 170:
                continue

            bullet_vx = math.cos(bullet.angle) * bullet.speed
            bullet_vy = math.sin(bullet.angle) * bullet.speed
            toward_bot = dx * bullet_vx + dy * bullet_vy
            if toward_bot > 0:
                return True
        return False

    def update_ai(self, target, obstacles, incoming_bullets):
        self.ai_timer += 1
        if self.ai_timer % 120 == 0:
            self.strafe_direction *= -1

        predicted_x = target.x + target.last_dx * 10
        predicted_y = target.y + target.last_dy * 10
        dx = predicted_x - self.x
        dy = predicted_y - self.y
        target_angle = math.atan2(dy, dx)
        angle_diff = normalize_angle(target_angle - self.angle)

        if angle_diff > 0.03:
            self.rotate(0.03)
        elif angle_diff < -0.03:
            self.rotate(-0.03)

        distance = math.hypot(dx, dy)
        direct_line_blocked = line_blocked_by_obstacles((self.x, self.y), (target.x, target.y), obstacles)

        if self.should_dodge(incoming_bullets):
            self.strafe(self.strafe_direction, obstacles, factor=1.1)
        elif direct_line_blocked:
            self.strafe(self.strafe_direction, obstacles, factor=0.9)
            if self.ai_timer % 45 == 0:
                self.strafe_direction *= -1
        elif distance > 240:
            self.move(1, obstacles)
        elif distance < 150:
            self.move(-0.7, obstacles)
        else:
            self.strafe(self.strafe_direction, obstacles, factor=0.7)

        if not direct_line_blocked and distance < 430 and abs(angle_diff) < 0.16:
            if random.random() < 0.07:
                self.shoot()

    def draw(self, surface):
        super().draw(surface)
        pygame.draw.circle(surface, YELLOW, (int(self.x), int(self.y)), 6)
        self.draw_hp_bar(surface, RED)
