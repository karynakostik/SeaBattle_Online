import pygame
import time

GRID_COLOR = (0, 255, 255)
SHIP_COLOR = (255, 0, 150)
WATER_COLOR = (18, 4, 36)
BACKGROUND_COLOR = (15, 15, 20)
WHITE = (255, 255, 255)
HIT_COLOR = (255, 50, 50)
MISS_COLOR = (0, 255, 255)

CELL_SIZE = 40


class Button:
    def __init__(self, x, y, width, height, text):
        self.rect = pygame.Rect(x, y, width, height)
        self.text = text
        self.color = (100, 0, 60)  # Темно-рожевий (у спокої)
        self.hover_color = SHIP_COLOR  # Яскраво-рожевий (при наведенні)
        self.text_color = WHITE
        self.font = pygame.font.SysFont("Arial", 16, bold=True)

    def draw(self, screen):
        # Малює кнопку та перевіряє наведення миші
        mouse_pos = pygame.mouse.get_pos()
        current_color = self.hover_color if self.rect.collidepoint(mouse_pos) else self.color

        # Малює заливку та неонову рамку
        pygame.draw.rect(screen, current_color, self.rect, border_radius=5)
        pygame.draw.rect(screen, GRID_COLOR, self.rect, 2, border_radius=5)

        text_surf = self.font.render(self.text, True, self.text_color)
        text_rect = text_surf.get_rect(center=self.rect.center)
        screen.blit(text_surf, text_rect)

    def is_clicked(self, event):
        # Перевіряє, чи клікнули на кнопку
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            return self.rect.collidepoint(pygame.mouse.get_pos())
        return False


class VisualBoard:
    def __init__(self, x_offset, y_offset, title):
        self.x_offset = x_offset
        self.y_offset = y_offset
        self.title = title
        self.board_size = 10
        self.font = pygame.font.SysFont("Arial", 20, bold=True)

    def draw(self, screen, game_board, show_ships=True, dx=0, dy=0):
        # dx, dy - зміщення для ефекту "трясучки екрана"
        x_off = self.x_offset + dx
        y_off = self.y_offset + dy

        # Заголовок поля
        title_surface = self.font.render(self.title, True, GRID_COLOR)
        screen.blit(title_surface, (x_off, y_off - 35))

        for row in range(self.board_size):
            for col in range(self.board_size):
                x = x_off + col * CELL_SIZE
                y = y_off + row * CELL_SIZE
                cell_rect = pygame.Rect(x, y, CELL_SIZE, CELL_SIZE)

                status = game_board.get_cell_status(row, col)

                # Тло води
                pygame.draw.rect(screen, WATER_COLOR, cell_rect)

                if status == 1 and show_ships:
                    pygame.draw.rect(screen, SHIP_COLOR, cell_rect)
                elif status == 3:
                    # Малює влучання як червоний квадрат із хрестиком
                    pygame.draw.rect(screen, HIT_COLOR, cell_rect)
                    pygame.draw.line(screen, WHITE, (x + 8, y + 8), (x + CELL_SIZE - 8, y + CELL_SIZE - 8), 3)
                    pygame.draw.line(screen, WHITE, (x + CELL_SIZE - 8, y + 8), (x + 8, y + CELL_SIZE - 8), 3)

                if status == 2:
                    pygame.draw.circle(screen, MISS_COLOR, cell_rect.center, 5)

                # Неонова сітка
                pygame.draw.rect(screen, GRID_COLOR, cell_rect, 1)

    def draw_ghost_ship(self, screen, row, col, length, orientation, is_valid):
        color = (0, 255, 255, 150) if is_valid else (255, 0, 0, 150)
        ghost_surface = pygame.Surface((CELL_SIZE, CELL_SIZE), pygame.SRCALPHA)
        ghost_surface.fill(color)

        for i in range(length):
            r = row if orientation == 'H' else row + i
            c = col + i if orientation == 'H' else col

            if 0 <= r < self.board_size and 0 <= c < self.board_size:
                x = self.x_offset + c * CELL_SIZE
                y = self.y_offset + r * CELL_SIZE
                screen.blit(ghost_surface, (x, y))

    def get_click_coordinates(self, pos):
        x, y = pos
        if (self.x_offset <= x < self.x_offset + self.board_size * CELL_SIZE and
                self.y_offset <= y < self.y_offset + self.board_size * CELL_SIZE):
            col = (x - self.x_offset) // CELL_SIZE
            row = (y - self.y_offset) // CELL_SIZE
            return row, col
        return None


class InputField:
    def __init__(self, x, y, width, height, text=''):
        self.rect = pygame.Rect(x, y, width, height)
        self.color_inactive = (100, 0, 60)
        self.color_active = SHIP_COLOR
        self.color = self.color_inactive
        self.text = text
        self.font = pygame.font.SysFont("Arial", 32, bold=True)
        self.active = False

        # Ініціалізуємо модуль для роботи з буфером обміну Windows
        if not pygame.scrap.get_init():
            pygame.scrap.init()

    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN:
            if self.rect.collidepoint(event.pos):
                self.active = not self.active
            else:
                self.active = False
            self.color = self.color_active if self.active else self.color_inactive

        if event.type == pygame.KEYDOWN:
            if self.active:
                if event.key == pygame.K_BACKSPACE:
                    self.text = self.text[:-1]
                # Обробка Ctrl+V (Вставка з буфера обміну)
                elif event.key == pygame.K_v and (pygame.key.get_mods() & pygame.KMOD_CTRL):
                    try:
                        clipboard_text = pygame.scrap.get(pygame.SCRAP_TEXT)
                        if clipboard_text:
                            # Декодуємо текст і очищаємо від сміттєвих символів
                            text_to_paste = clipboard_text.decode('utf-8').strip('\x00')
                            # Беремо тільки цифри і слідкуємо, щоб не було більше 4
                            for char in text_to_paste:
                                if char.isdigit() and len(self.text) < 4:
                                    self.text += char
                    except Exception:
                        pass  # Якщо в буфері картинка або порожньо, просто ігноруємо
                else:
                    if len(self.text) < 4 and event.unicode.isdigit():
                        self.text += event.unicode

    def draw(self, screen):
        # Малюємо поле вводу
        pygame.draw.rect(screen, self.color, self.rect, border_radius=5)
        pygame.draw.rect(screen, GRID_COLOR, self.rect, 2, border_radius=5)

        # Відображаємо текст
        text_surface = self.font.render(self.text, True, WHITE)
        text_rect = text_surface.get_rect(center=self.rect.center)
        screen.blit(text_surface, text_rect)

        # Малюємо курсор, що блимає
        if self.active:
            # Блимає двічі на секунду
            if time.time() % 1 > 0.5:
                # Ставимо лінію одразу після тексту (або по центру, якщо порожньо)
                cursor_x = text_rect.right + 2 if self.text else self.rect.centerx
                pygame.draw.line(screen, WHITE, (cursor_x, text_rect.top), (cursor_x, text_rect.bottom), 2)