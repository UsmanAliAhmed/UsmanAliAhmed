import socket
import json
import threading

# Lightweight multi-thread socket relay server for Migi AI Remote Link
# Handles bidirectional message routing between Phone and PC clients across the globe.
class MigiRelayServer:
    def __init__(self, host="0.0.0.0", port=9091):
        self.host = host
        self.port = port
        self.pc_clients = {}     # Maps link_code -> socket
        self.phone_clients = {}  # Maps link_code -> socket
        self.lock = threading.Lock()

    def start(self):
        server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server.bind((self.host, self.port))
        server.listen(100)
        print(f"Migi Remote Relay Server started on port {self.port}...")

        while True:
            try:
                client_sock, client_addr = server.accept()
                threading.Thread(target=self.handle_client, args=(client_sock, client_addr), daemon=True).start()
            except Exception as e:
                print(f"Relay Server Error: {e}")
                break

    def handle_client(self, sock, addr):
        print(f"New client connected from {addr}")
        buffer = ""
        link_code = None
        client_type = None # "pc" or "phone"

        try:
            while True:
                data = sock.recv(4096).decode('utf-8')
                if not data:
                    break
                buffer += data
                while "\n" in buffer:
                    line, buffer = buffer.split("\n", 1)
                    if line.strip():
                        payload = json.loads(line)
                        msg_type = payload.get("type")
                        code = payload.get("code", "").upper()

                        if msg_type == "register_pc":
                            link_code = code
                            client_type = "pc"
                            with self.lock:
                                self.pc_clients[link_code] = sock
                            print(f"🖥 Registered PC Companion with code: {link_code}")

                            # Reply confirmation
                            sock.sendall((json.dumps({"status": "linked"}) + "\n").encode('utf-8'))

                        elif msg_type == "register_phone":
                            link_code = code
                            client_type = "phone"
                            with self.lock:
                                self.phone_clients[link_code] = sock
                            print(f"📱 Registered Migi Phone App with code: {link_code}")

                            # Reply confirmation
                            sock.sendall((json.dumps({"status": "linked"}) + "\n").encode('utf-8'))

                        elif msg_type == "phone_command":
                            # Relay command from phone to matching PC
                            target_code = code
                            command = payload.get("command")
                            print(f"Relaying command to PC [{target_code}]: {command}")

                            with self.lock:
                                pc_sock = self.pc_clients.get(target_code)

                            if pc_sock:
                                try:
                                    pc_payload = {"command": command}
                                    pc_sock.sendall((json.dumps(pc_payload) + "\n").encode('utf-8'))
                                except Exception:
                                    sock.sendall((json.dumps({"status": "error", "message": "PC is offline"}) + "\n").encode('utf-8'))
                            else:
                                sock.sendall((json.dumps({"status": "error", "message": "PC Companion not found for this code"}) + "\n").encode('utf-8'))

                        elif msg_type == "pc_outcome":
                            # Relay execution result from PC back to matching phone
                            target_code = code
                            message = payload.get("message")
                            print(f"Relaying outcome to Phone [{target_code}]: {message}")

                            with self.lock:
                                phone_sock = self.phone_clients.get(target_code)

                            if phone_sock:
                                try:
                                    phone_payload = {"status": "outcome", "message": message}
                                    phone_sock.sendall((json.dumps(phone_payload) + "\n").encode('utf-8'))
                                except Exception:
                                    pass

        except Exception as e:
            print(f"Error handling connection {addr}: {e}")
        finally:
            sock.close()
            with self.lock:
                if client_type == "pc" and link_code in self.pc_clients:
                    del self.pc_clients[link_code]
                    print(f"🖥 PC Client Disconnected for code: {link_code}")
                elif client_type == "phone" and link_code in self.phone_clients:
                    del self.phone_clients[link_code]
                    print(f"📱 Phone Client Disconnected for code: {link_code}")

if __name__ == "__main__":
    server = MigiRelayServer()
    server.start()
