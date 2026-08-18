import sys
import json
import socket
import threading
import time
import random
from player import PLATFORMS, SCREEN_WIDTH

SERVER_IP = "0.0.0.0"
PORT = 5555
MATCH_DURATION = 90
POST_MATCH_DURATION = 10  
COOLDOWN_TIME = 2.0

class GameServer:
    def __init__(self):
        self.server_socket = socket.socket(
            socket.AF_INET, socket.SOCK_STREAM
        )
        self.players = {}
        self.current_it = None
        self.start_time = None
        self.lock = threading.Lock()
        
        self.match_started = False
        self.countdown_active = False
        self.countdown_value = 5
        self.post_match_active = False

    def start(self):
        try:
            self.server_socket.bind((SERVER_IP, PORT))
            self.server_socket.listen()
            print(f"[LOG] Active on port {PORT}.")
            print("=========================================")
            print("Press 'Enter' to begin match")
            print("=========================================")
            
            threading.Thread(
                target=self.wait_for_host, daemon=True
            ).start()
            
            threading.Thread(
                target=self.match_lifecycle_watchdog, daemon=True
            ).start()
        except Exception as e:
            print(f"[ERROR] Server: {e}")
            return

        while True:
            try:
                conn, addr = self.server_socket.accept()
                player_id = f"{addr}:{addr}"
                sx, sy = self.get_random_spawn()
                
                with self.lock:
                    is_it = (len(self.players) == 0)
                    if is_it:
                        self.current_it = player_id
                    self.players[player_id] = {
                        "x": sx, "y": sy, 
                        "dx": 0, "dy": 0, 
                        "is_it": is_it, 
                        "tag_cooldown": 0.0
                    }
                
                threading.Thread(
                    target=self.handle_client, 
                    args=(conn, player_id), 
                    daemon=True
                ).start()
            except:
                break

    def wait_for_host(self):
        input() 
        self.trigger_countdown_sequence()

    def trigger_countdown_sequence(self):
        with self.lock:
            self.countdown_active = True
            self.match_started = False
            self.post_match_active = False
            
            for pid in self.players:
                rx, ry = self.get_random_spawn()
                self.players[pid]["x"] = rx
                self.players[pid]["y"] = ry
                self.players[pid]["tag_cooldown"] = 0.0
        
        for i in range(5, 0, -1):
            with self.lock:
                self.countdown_value = i
            print(f"[LOG] Starting in {i}...")
            time.sleep(1.0)
            
        with self.lock:
            self.countdown_active = False
            self.match_started = True
            self.start_time = time.time()
        print("\n[LOG] Match started!")

    def match_lifecycle_watchdog(self):
        while True:
            time.sleep(0.5)
            with self.lock:
                if not self.match_started or self.post_match_active:
                    continue
                
                elapsed = int(time.time() - self.start_time)
                if elapsed >= MATCH_DURATION:
                    self.post_match_active = True
                    print(f"\n[LOG] Round ended")
            
            if self.post_match_active:
                time.sleep(POST_MATCH_DURATION)
                print("\n[LOG] Restarting match...")
                self.trigger_countdown_sequence()

    def handle_client(self, conn, player_id):
        try:
            init_msg = json.dumps({"id": player_id}) + "\n"
            conn.sendall(init_msg.encode('utf-8'))
        except:
            return

        buffer = ""
        while True:
            try:
                data = conn.recv(4096).decode('utf-8')
                if not data:
                    break
                
                buffer += data
                while "\n" in buffer:
                    line, buffer = buffer.split("\n", 1)
                    if not line.strip():
                        continue
                        
                    client_data = json.loads(line)
                    current_time = time.time()
                    
                    with self.lock:
                        if player_id in self.players:
                            p = self.players[player_id]
                            if client_data["x"] != -1 and client_data["y"] != -1:
                                p["x"] = client_data["x"]
                                p["y"] = client_data["y"]
                            p["dx"] = client_data.get("dx", 0)
                            p["dy"] = client_data.get("dy", 0)
                            
                            for pid in self.players:
                                cd = self.players[pid]
                                if cd["tag_cooldown"] > 0:
                                    if current_time > cd["tag_cooldown"]:
                                        cd["tag_cooldown"] = 0.0
                            
                            self.check_tags(current_time)
                            
                            if self.match_started:
                                elapsed = int(current_time - self.start_time)
                                time_left = max(0, MATCH_DURATION - elapsed)
                            elif self.countdown_active:
                                time_left = self.countdown_value
                            else:
                                time_left = MATCH_DURATION
                            
                            payload = {
                                "players": self.players, 
                                "time_left": time_left,
                                "started": self.match_started,
                                "counting": self.countdown_active
                            }
                            resp = json.dumps(payload) + "\n"
                            conn.sendall(resp.encode('utf-8'))
            except:
                break

        with self.lock:
            if player_id in self.players:
                del self.players[player_id]
            if self.current_it == player_id and self.players:
                self.current_it = list(self.players.keys())[0]
                self.players[self.current_it]["is_it"] = True
        conn.close()

    def get_random_spawn(self):
        if not PLATFORMS: return 200, 200
        plat = random.choice(PLATFORMS)
        min_x = max(0, plat.left + 5)
        max_x = min(SCREEN_WIDTH - 40, plat.right - 41)
        spawn_x = plat.left if min_x >= max_x else random.randint(min_x, max_x)
        return spawn_x, (plat.top - 36)

    def check_tags(self, current_time):
        if not self.match_started or self.post_match_active:
            return
        if not self.current_it or self.current_it not in self.players:
            return
            
        it_data = self.players[self.current_it]
        if it_data["tag_cooldown"] > 0:
            return
            
        it_x, it_y = it_data["x"], it_data["y"]
        for pid, pdata in self.players.items():
            if pid == self.current_it:
                continue
            
            px, py = pdata["x"], pdata["y"]
            if (it_x < px + 36 and it_x + 36 > px and it_y < py + 36 and it_y + 36 > py):
                self.players[self.current_it]["is_it"] = False
                self.players[self.current_it]["tag_cooldown"] = current_time + COOLDOWN_TIME
                self.players[pid]["is_it"] = True
                self.players[pid]["tag_cooldown"] = current_time + COOLDOWN_TIME
                self.current_it = pid
                break

if __name__ == "__main__":
    server = GameServer()
    server.start()