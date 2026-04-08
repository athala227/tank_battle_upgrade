import math


def clamp(value, minimum, maximum):
    return max(minimum, min(maximum, value))


def normalize_angle(angle):
    return (angle + math.pi) % (2 * math.pi) - math.pi


def circle_rect_collision(cx, cy, radius, rect):
    closest_x = clamp(cx, rect.left, rect.right)
    closest_y = clamp(cy, rect.top, rect.bottom)
    dx = cx - closest_x
    dy = cy - closest_y
    return dx * dx + dy * dy <= radius * radius


def line_blocked_by_obstacles(start, end, obstacles):
    for obstacle in obstacles:
        if obstacle.rect.clipline(start, end):
            return True
    return False
