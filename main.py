import sys
import queue
import random
import pygame
from game_logic import GameBoard
from gui import VisualBoard, Button, InputField, BACKGROUND_COLOR, WHITE
from network import NetworkManager

pygame.init()

SCREEN_WIDTH = 1200
SCREEN_HEIGHT = 700
screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption("Морський бій онлайн")

clock = pygame.time.Clock()
FPS = 60


def draw_fleet_status(screen, font, title, x, y, counts, sunk_or_placed, is_enemy=False):
    title_surf = font.render(title, True, (0, 255, 255))
    screen.blit(title_surf, (x, y))

    y_off = y + 25
    for length in [4, 3, 2, 1]:
        total = counts[length]
        current = sunk_or_placed.get(length, 0)

        if is_enemy:
            left = total - current
            text = f"[{length}-палубні] Живі: {left}"
            color = (0, 255, 255) if left > 0 else (100, 100, 100)
        else:
            left = total - current
            text = f"[{length}-палубні] Залишилось: {left}"
            color = (255, 0, 150) if left > 0 else (100, 100, 100)

        surf = font.render(text, True, color)
        screen.blit(surf, (x, y_off))
        y_off += 20


# Функція для швидкого завантаження стану після підключення до кімнати
def sync_initial_data(network, my_id, my_logic, enemy_logic):
    my_ships = network.get_my_ships()
    opp_ships = network.get_opponent_ships()
    if my_ships:
        for ship in my_ships:
            my_logic.place_ship(ship['length'], ship['orientation'], ship['row'], ship['col'])
        network.set_ready()
        if opp_ships:
            for ship in opp_ships:
                enemy_logic.place_ship(ship['length'], ship['orientation'], ship['row'], ship['col'])
            for shot in network.get_shot_history():
                if shot['player'] != my_id:
                    my_logic.receive_shot(shot['row'], shot['col'])
                else:
                    enemy_logic.receive_shot(shot['row'], shot['col'])
            return "PLAYING"
        return "WAITING_FOR_OPPONENT"
    return "SETUP"


def main():
    game_state = "MAIN_MENU"
    room_code = ""
    my_player_id = 0
    network = None
    incoming_shots = queue.Queue()

    my_logic_board = GameBoard()
    enemy_logic_board = GameBoard()

    my_visual_board = VisualBoard(x_offset=100, y_offset=150, title="МОЄ ПОЛЕ")
    enemy_visual_board = VisualBoard(x_offset=700, y_offset=150, title="ПОЛЕ СУПЕРНИКА")

    # --- UI Елементи ---
    btn_create = Button(x=SCREEN_WIDTH // 2 - 125, y=250, width=250, height=50, text="СТВОРИТИ НОВУ ГРУ")
    btn_join = Button(x=SCREEN_WIDTH // 2 - 125, y=450, width=250, height=50, text="ПРИЄДНАТИСЯ ДО ДРУГА")
    btn_join.color, btn_join.hover_color = (0, 100, 150), (0, 200, 255)  # Синювата кнопка

    input_code = InputField(x=SCREEN_WIDTH // 2 - 75, y=380, width=150, height=50, text="")

    btn_reset = Button(x=320, y=570, width=180, height=40, text="ОЧИСТИТИ ПОЛЕ (R)")
    btn_ready = Button(x=320, y=620, width=180, height=40, text="ГОТОВИЙ БОРОТИСЯ!")
    btn_ready.color, btn_ready.hover_color = (0, 150, 50), (0, 255, 100)

    btn_menu = Button(x=SCREEN_WIDTH // 2 - 150, y=620, width=300, height=50, text="ПОВЕРНУТИСЯ В МЕНЮ")
    btn_menu.color, btn_menu.hover_color = (150, 0, 100), (255, 0, 150)

    fleet_to_place = [4, 3, 3, 2, 2, 2, 1, 1, 1, 1]
    total_fleet_counts = {4: 1, 3: 2, 2: 3, 1: 4}
    current_ship_index = 0
    current_orientation = 'H'
    shake_frames = 0

    ui_font = pygame.font.SysFont("Arial", 20, bold=True)
    small_font = pygame.font.SysFont("Arial", 16, bold=True)
    title_font = pygame.font.SysFont("Arial", 70, bold=True)
    end_font = pygame.font.SysFont("Arial", 60, bold=True)

    running = True
    while running:
        my_score = sum(row.count(3) for row in enemy_logic_board.grid)
        enemy_score = sum(row.count(3) for row in my_logic_board.grid)

        # Перевірка переможця
        if game_state == "PLAYING":
            if my_score == 20:
                game_state = "VICTORY"
            elif enemy_score == 20:
                game_state = "DEFEAT"

            try:
                enemy_shot = incoming_shots.get_nowait()
                res = my_logic_board.receive_shot(enemy_shot['row'], enemy_shot['col'])
                if res in ["HIT", "SUNK"]: shake_frames = 15
            except queue.Empty:
                pass

        elif game_state == "WAITING_FOR_OPPONENT":
            if network.are_both_ready():
                opp_ships = network.get_opponent_ships()
                if opp_ships:
                    enemy_logic_board.ships = []
                    enemy_logic_board.grid = [[0 for _ in range(10)] for _ in range(10)]
                    for ship in opp_ships:
                        enemy_logic_board.place_ship(ship['length'], ship['orientation'], ship['row'], ship['col'])
                    game_state = "PLAYING"

        # --- ОБРОБКА ПОДІЙ ---
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            # Обробка Головного Меню
            if game_state == "MAIN_MENU":
                input_code.handle_event(event)

                if btn_create.is_clicked(event):
                    room_code = str(random.randint(1000, 9999))
                    my_player_id = 1
                    network = NetworkManager(room_code, my_player_id)
                    network.reset_game()  # Скидаємо сміття в новій кімнаті
                    network.start_listening(incoming_shots)
                    game_state = "SETUP"

                elif btn_join.is_clicked(event):
                    if len(input_code.text) == 4:  # Перевірка, чи введено 4 цифри
                        room_code = input_code.text
                        my_player_id = 2
                        network = NetworkManager(room_code, my_player_id)
                        network.start_listening(incoming_shots)
                        # Завантажуємо стан, якщо ми перепідключаємося
                        game_state = sync_initial_data(network, my_player_id, my_logic_board, enemy_logic_board)

            elif game_state in ["VICTORY", "DEFEAT"]:
                if btn_menu.is_clicked(event):
                    # Повне скидання локального стану для нової гри
                    game_state = "MAIN_MENU"
                    room_code = ""
                    network = None
                    incoming_shots = queue.Queue()
                    my_logic_board = GameBoard()
                    enemy_logic_board = GameBoard()
                    current_ship_index = 0
                    current_orientation = 'H'

            # Обробка подій у Грі
            elif game_state in ["SETUP", "PLAYING"]:
                if event.type == pygame.KEYDOWN and game_state == "SETUP" and event.key == pygame.K_r:
                    my_logic_board = GameBoard()
                    current_ship_index = 0

                elif game_state == "SETUP" and btn_reset.is_clicked(event):
                    my_logic_board = GameBoard()
                    current_ship_index = 0

                elif game_state == "SETUP" and current_ship_index >= len(fleet_to_place) and btn_ready.is_clicked(
                        event):
                    network.save_ships(my_logic_board.ships)
                    network.set_ready()
                    game_state = "WAITING_FOR_OPPONENT"

                elif event.type == pygame.MOUSEBUTTONDOWN:
                    mouse_pos = pygame.mouse.get_pos()
                    if game_state == "SETUP" and current_ship_index < len(fleet_to_place):
                        if event.button == 3:
                            current_orientation = 'V' if current_orientation == 'H' else 'H'
                        elif event.button == 1 and not btn_reset.rect.collidepoint(mouse_pos):
                            clicked_my_cell = my_visual_board.get_click_coordinates(mouse_pos)
                            if clicked_my_cell:
                                r, c = clicked_my_cell
                                if my_logic_board.place_ship(fleet_to_place[current_ship_index], current_orientation, r,
                                                             c):
                                    current_ship_index += 1

                    elif game_state == "PLAYING" and event.button == 1:
                        if network.get_current_turn() != my_player_id: continue
                        clicked_enemy_cell = enemy_visual_board.get_click_coordinates(mouse_pos)
                        if clicked_enemy_cell:
                            r, c = clicked_enemy_cell
                            result = enemy_logic_board.receive_shot(r, c)
                            if result != "ALREADY_SHOT":
                                network.send_shot(r, c, result)
                                if result in ["HIT", "SUNK"]: shake_frames = 15

        # --- ВІЗУАЛІЗАЦІЯ ---
        screen.fill(BACKGROUND_COLOR)

        if game_state == "MAIN_MENU":
            # Малюємо меню
            title = title_font.render("МОРСЬКИЙ БІЙ", True, (255, 0, 150))
            screen.blit(title, title.get_rect(center=(SCREEN_WIDTH // 2, 120)))

            btn_create.draw(screen)

            # Текст підказки для поля вводу
            join_hint = small_font.render("Введіть код кімнати друга:", True, (0, 255, 255))
            screen.blit(join_hint, join_hint.get_rect(center=(SCREEN_WIDTH // 2, 350)))

            input_code.draw(screen)
            btn_join.draw(screen)

        else:
            room_text = ui_font.render(f"КІМНАТА: {room_code}", True, (255, 0, 150))
            room_rect = room_text.get_rect(topright=(SCREEN_WIDTH - 20, 20))
            screen.blit(room_text, room_rect)

            dx, dy = 0, 0
            if shake_frames > 0:
                dx = random.randint(-6, 6)
                dy = random.randint(-6, 6)
                shake_frames -= 1

            my_visual_board.draw(screen, my_logic_board, show_ships=True, dx=dx, dy=dy)
            enemy_visual_board.draw(screen, enemy_logic_board, show_ships=False, dx=dx, dy=dy)

            if game_state == "SETUP" and current_ship_index < len(fleet_to_place):
                mouse_pos = pygame.mouse.get_pos()
                hover_cell = my_visual_board.get_click_coordinates(mouse_pos)
                if hover_cell:
                    r, c = hover_cell
                    is_valid = my_logic_board.can_place_ship(fleet_to_place[current_ship_index], current_orientation, r,
                                                             c)
                    my_visual_board.draw_ghost_ship(screen, r, c, fleet_to_place[current_ship_index],
                                                    current_orientation, is_valid)

            score_text = ui_font.render(f"Збито палуб: {my_score}/20  |  Суперник збив: {enemy_score}/20", True,
                                        (0, 255, 255))
            screen.blit(score_text, score_text.get_rect(center=(SCREEN_WIDTH // 2, 100)))

            if game_state == "SETUP":
                screen.blit(ui_font.render("ЕТАП ПІДГОТОВКИ: РОЗСТАВТЕ СВІЙ ФЛОТ", True, (255, 0, 150)), (100, 20))
                if current_ship_index < len(fleet_to_place):
                    orient_text = "Горизонтально ↔" if current_orientation == 'H' else "Вертикально ↕"
                    screen.blit(ui_font.render(
                        f"Ставимо: {fleet_to_place[current_ship_index]}-пал. | {orient_text} (ПКМ - поворот)", True,
                        WHITE), (100, 55))
                else:
                    screen.blit(
                        ui_font.render("Усі кораблі на полі! Натисніть 'ГОТОВИЙ', щоб почати.", True, (0, 255, 100)),
                        (100, 55))

                btn_reset.draw(screen)
                if current_ship_index >= len(fleet_to_place): btn_ready.draw(screen)

                placed_counts = {4: 0, 3: 0, 2: 0, 1: 0}
                for i in range(current_ship_index): placed_counts[fleet_to_place[i]] += 1
                draw_fleet_status(screen, small_font, "ВАШ ФЛОТ", 100, 570, total_fleet_counts, placed_counts,
                                  is_enemy=False)

            elif game_state == "WAITING_FOR_OPPONENT":
                screen.blit(ui_font.render("ОЧІКУВАННЯ: Очікуємо суперника...", True, (255, 150, 50)), (100, 50))

            elif game_state == "PLAYING":
                turn = network.get_current_turn()
                text = "ВАШ ХІД!" if turn == my_player_id else "ХІД СУПЕРНИКА..."
                color = (0, 255, 255) if turn == my_player_id else (100, 100, 100)
                screen.blit(ui_font.render(text, True, color), (100, 50))

                sunk_counts = {4: 0, 3: 0, 2: 0, 1: 0}
                for ship in enemy_logic_board.ships:
                    if ship.is_sunk(): sunk_counts[ship.length] += 1
                draw_fleet_status(screen, small_font, "ФЛОТ СУПЕРНИКА", 700, 570, total_fleet_counts, sunk_counts,
                                  is_enemy=True)

            elif game_state == "VICTORY":
                screen.blit(end_font.render("ВИ ПЕРЕМОГЛИ!", True, (0, 255, 255)),
                            end_font.render("ВИ ПЕРЕМОГЛИ!", True, WHITE).get_rect(center=(SCREEN_WIDTH // 2, 40)))
                btn_menu.draw(screen)

            elif game_state == "DEFEAT":
                screen.blit(end_font.render("ВИ ПРОГРАЛИ...", True, (255, 0, 150)),
                            end_font.render("ВИ ПРОГРАЛИ...", True, WHITE).get_rect(center=(SCREEN_WIDTH // 2, 40)))
                btn_menu.draw(screen)
        pygame.display.flip()
        clock.tick(FPS)

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()