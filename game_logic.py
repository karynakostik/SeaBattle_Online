class Ship:
    def __init__(self, length, orientation, start_row, start_col):
        """Клас корабля
        length: розмір (від 1 до 4 палуб)
        orientation: 'H' (горизонтальний), 'V' (вертикальний)
        start_row, start_col: початкова клітинка (голова корабля)
        """
        self.length = length
        self.orientation = orientation
        self.start_row = start_row
        self.start_col = start_col
        self.coordinates = []  # Список кортежів усіх клітинок, які займає корабель
        self.hits = 0  # Кількість влучань у цей корабель

        self.calculate_coordinates()

    def calculate_coordinates(self):
        # Обчислює всі клітинки, які займає корабель відповідно до його орієнтації
        for i in range(self.length):
            if self.orientation == 'H':
                self.coordinates.append((self.start_row, self.start_col + i))
            elif self.orientation == 'V':
                self.coordinates.append((self.start_row + i, self.start_col))

    def is_sunk(self):
        # Перевіряє, чи повністю потоплений корабель
        return self.hits >= self.length


class GameBoard:
    def __init__(self):
        # Ініціалізація ігрового поля 10х10
        self.size = 10
        self.grid = [[0 for _ in range(self.size)] for _ in range(self.size)]
        self.ships = []  # Тут зберігатимуться створені об'єкти класу Ship

    def get_cell_status(self, row, col):
        if 0 <= row < self.size and 0 <= col < self.size:
            return self.grid[row][col]
        return None

    def can_place_ship(self, length, orientation, row, col):
        # Перевіряє за правилами гри, чи можна поставити сюди корабель
        temp_ship = Ship(length, orientation, row, col)

        for r, c in temp_ship.coordinates:
            if not (0 <= r < self.size and 0 <= c < self.size):
                return False

            for dr in [-1, 0, 1]:
                for dc in [-1, 0, 1]:
                    check_r, check_c = r + dr, c + dc
                    if 0 <= check_r < self.size and 0 <= check_c < self.size:
                        if self.grid[check_r][check_c] == 1:
                            return False
        return True

    def place_ship(self, length, orientation, row, col):
        # Ставить корабель на поле, якщо це дозволено правилами
        if self.can_place_ship(length, orientation, row, col):
            new_ship = Ship(length, orientation, row, col)
            self.ships.append(new_ship)

            for r, c in new_ship.coordinates:
                self.grid[r][c] = 1
            return True
        return False

    def mark_halo_around_sunk_ship(self, ship):
        # Автоматично ставить промахи (крапки) навколо потопленого корабля
        for r, c in ship.coordinates:
            # Проходимося по квадрату 3х3 навколо кожної палуби корабля
            for dr in [-1, 0, 1]:
                for dc in [-1, 0, 1]:
                    check_r, check_c = r + dr, c + dc
                    if 0 <= check_r < self.size and 0 <= check_c < self.size:
                        # Якщо клітинка порожня (вода), перетворюємо її на промах (2)
                        if self.grid[check_r][check_c] == 0:
                            self.grid[check_r][check_c] = 2

    def receive_shot(self, row, col):
        #ОНОВЛЕНИЙ МЕТОД: Обробка пострілу з перевіркою на потоплення
        current_status = self.get_cell_status(row, col)

        if current_status == 0:
            self.grid[row][col] = 2  # Мимо
            return "MISS"

        elif current_status == 1:
            self.grid[row][col] = 3  # Влучили

            # Шукаємо, якому кораблю належить палуба
            for ship in self.ships:
                if (row, col) in ship.coordinates:
                    ship.hits += 1

                    # Якщо після влучання корабель потонув:
                    if ship.is_sunk():
                        self.mark_halo_around_sunk_ship(ship)  # Малюємо крапки!
                        return "SUNK"

                    return "HIT"

        return "ALREADY_SHOT"