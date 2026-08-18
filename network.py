import json
import socket
import threading
import random
import pygame

PORT = 5555

class GameClient:
    def __init__(self, target_ip):
        self.socket = socket.socket(
            socket.AF_INET, socket.SOCK_STREAM
        )
        self.countdown_active = False
        self.target_ip = target_ip
        self.my_id = None
        self.all_players = {}
        self.time_left = 90
        self.trail_histories = {}
        self.buffer = ""
        self.lock = threading.Lock()
        self.running = True
        
        self.out_x = None
        self.out_y = None
        self.out_dx = 0
        self.out_dy = 0
        self.match_started = False

    def connect(self):
        try:
            self.socket.settimeout(4.0)
            self.socket.connect(
                (self.target_ip, PORT)
            )
            
            initial_data = ""
            while "\n" not in initial_data:
                chunk = self.socket.recv(1024)
                initial_data += chunk.decode('utf-8')
                
            line, self.buffer = initial_data.split(
                "\n", 1
            )
            init_data = json.loads(line)
            self.my_id = init_data["id"]
            self.socket.settimeout(None)
            
            threading.Thread(
                target=self.network_loop, 
                daemon=True
            ).start()
            return True
        except Exception as e:
            print(f"[ERROR] Network: Failed to initialize: {e}")
            return False

    def update_local_state(self, x, y, dx, dy):
        with self.lock:
            if self.out_x is None or self.out_y is None:
                return
            self.out_x = x
            self.out_y = y
            self.out_dx = dx
            self.out_dy = dy

    def network_loop(self):
        while self.running:
            try:
                with self.lock:
                    if self.out_x is None and self.my_id in self.all_players:
                        if self.all_players[self.my_id]["x"] != -1:
                            self.out_x = self.all_players[self.my_id]["x"]
                            self.out_y = self.all_players[self.my_id]["y"]

                    current_x = self.out_x if self.out_x is not None else -1
                    current_y = self.out_y if self.out_y is not None else -1

                    payload = json.dumps({
                        "x": current_x, 
                        "y": current_y, 
                        "dx": self.out_dx, 
                        "dy": self.out_dy
                    }) + "\n"

                self.socket.sendall(
                    payload.encode('utf-8')
                )
                
                resp = self.socket.recv(4096)
                response = resp.decode('utf-8')
                if response:
                    self.buffer += response
                    latest_frame = None
                    while "\n" in self.buffer:
                        line, self.buffer = (
                            self.buffer.split("\n", 1)
                        )
                        if line.strip():
                            latest_frame = line
                    
                    if latest_frame:
                        data = json.loads(latest_frame)
                        with self.lock:
                            self.all_players = data["players"]
                            self.time_left = data["time_left"]
                            self.match_started = data.get("started", False)
                            self.countdown_active = data.get("counting", False)
                        self.update_trails()
            except:
                break
            pygame.time.wait(15)

    def update_trails(self):
        with self.lock:
            for pid, data in self.all_players.items():
                if pid not in self.trail_histories:
                    self.trail_histories[pid] = []
                
                cx = data["x"] + 18
                cy = data["y"] + 18
                
                vx = data.get("dx", 0) * 1.2
                vy = data.get("dy", 0) * 1.2
                ox = cx - vx + random.uniform(-1, 1)
                oy = cy - vy + random.uniform(-1, 1)
                
                self.trail_histories[pid].append(
                    (ox, oy)
                )
                if len(self.trail_histories[pid]) > 15:
                    self.trail_histories[pid].pop(0)