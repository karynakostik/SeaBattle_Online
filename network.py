import pyrebase
import os
import sys
from dotenv import load_dotenv

# Шукаємо файл .env або в папці проєкту, або всередині зібраного .exe
if getattr(sys, 'frozen', False):
    base_path = sys._MEIPASS
else:
    base_path = os.path.dirname(os.path.abspath(__file__))

env_path = os.path.join(base_path, '.env')
load_dotenv(env_path)

config = {
    "apiKey": os.getenv("FIREBASE_API_KEY"),
    "authDomain": os.getenv("FIREBASE_AUTH_DOMAIN"),
    "databaseURL": os.getenv("FIREBASE_DATABASE_URL"),
    "projectId": os.getenv("FIREBASE_PROJECT_ID"),
    "storageBucket": os.getenv("FIREBASE_STORAGE_BUCKET"),
    "messagingSenderId": os.getenv("FIREBASE_MESSAGING_SENDER_ID"),
    "appId": os.getenv("FIREBASE_APP_ID")
}

firebase = pyrebase.initialize_app(config)
db = firebase.database()

class NetworkManager:
    # передаємо game_id (номер кімнати)
    def __init__(self, game_id, player_id):
        self.game_id = str(game_id)
        self.player_id = player_id
        self.stream = None

    def get_current_turn(self):
        turn = db.child("games").child(self.game_id).child("turn").get().val()
        return turn if turn is not None else 1

    def set_ready(self):
        db.child("games").child(self.game_id).child(f"player_{self.player_id}_ready").set(True)

    def are_both_ready(self):
        p1 = db.child("games").child(self.game_id).child("player_1_ready").get().val()
        p2 = db.child("games").child(self.game_id).child("player_2_ready").get().val()
        return p1 == True and p2 == True

    def save_ships(self, ships):
        ships_data = [{"length": s.length, "orientation": s.orientation, "row": s.start_row, "col": s.start_col} for s in ships]
        db.child("games").child(self.game_id).child(f"player_{self.player_id}_ships").set(ships_data)

    def get_my_ships(self):
        return db.child("games").child(self.game_id).child(f"player_{self.player_id}_ships").get().val()

    def get_opponent_ships(self):
        opponent_id = 2 if self.player_id == 1 else 1
        return db.child("games").child(self.game_id).child(f"player_{opponent_id}_ships").get().val()

    def send_shot(self, row, col, result):
        data = {"row": row, "col": col, "result": result, "player": self.player_id}
        db.child("games").child(self.game_id).child("last_shot").set(data)
        db.child("games").child(self.game_id).child("shots").push(data)

        next_turn = 2 if self.player_id == 1 else 1
        db.child("games").child(self.game_id).child("turn").set(next_turn)

    def get_shot_history(self):
        shots_dict = db.child("games").child(self.game_id).child("shots").get().val()
        if shots_dict:
            return list(shots_dict.values())
        return []

    def start_listening(self, incoming_queue):
        def stream_handler(message):
            path = message['path']
            data = message['data']
            if data is None: return

            shot_data = None
            if path == '/last_shot':
                shot_data = data
            elif path == '/' and isinstance(data, dict) and 'last_shot' in data:
                shot_data = data['last_shot']

            if shot_data and shot_data.get('player') != self.player_id:
                incoming_queue.put(shot_data)

        self.stream = db.child("games").child(self.game_id).stream(stream_handler)

    def reset_game(self):
        db.child("games").child(self.game_id).child("last_shot").set({"row": -1, "col": -1, "result": "RESET", "player": 0})
        db.child("games").child(self.game_id).child("turn").set(1)
        db.child("games").child(self.game_id).child("player_1_ready").set(False)
        db.child("games").child(self.game_id).child("player_2_ready").set(False)
        db.child("games").child(self.game_id).child("player_1_ships").remove()
        db.child("games").child(self.game_id).child("player_2_ships").remove()
        db.child("games").child(self.game_id).child("shots").remove()
        print(f"[Мережа] Кімнату {self.game_id} очищено.")