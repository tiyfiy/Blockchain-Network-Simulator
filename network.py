import socket
import threading
import time
from block import Block
from config import (
    PORT_RANGE_START,
    PORT_RANGE_END,
    SOCKET_TIMEOUT,
    RECV_TIMEOUT,
    RECV_BUFFER_SIZE,
    SEND_DELAY,
)


class NetworkManager:
    def __init__(self, on_blockchain_received, on_status_update):
        self.on_blockchain_received = on_blockchain_received
        self.on_status_update = on_status_update
        
        self.server_socket = None
        self.client_socket = None
        self.connected_clients = []
        self.socket_lock = threading.Lock()
        self.port = None

    def create_server(self):
        for port in range(PORT_RANGE_START, PORT_RANGE_END):
            try:
                s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                s.bind(("", port))
                s.listen(5)
                self.server_socket = s
                self.port = port
                
                server_thread = threading.Thread(target=self._accept_clients)
                server_thread.daemon = True
                server_thread.start()
                
                return port
            except OSError:
                continue
        return None

    def connect_to_peer(self, port):
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.settimeout(SOCKET_TIMEOUT)
            s.connect(("localhost", port))
            s.settimeout(RECV_TIMEOUT)

            with self.socket_lock:
                if self.client_socket:
                    try:
                        self.client_socket.close()
                    except:
                        pass
                self.client_socket = s

            receive_thread = threading.Thread(target=self._receive_messages)
            receive_thread.daemon = True
            receive_thread.start()
            
            return True
        except (ConnectionRefusedError, socket.timeout, OSError) as e:
            self.on_status_update(f"Connection failed: {e}\n", "error")
            return False

    def broadcast_blockchain(self, blockchain, difficulty):
        with self.socket_lock:
            if not self.server_socket or not self.connected_clients:
                return
                
            clients_to_remove = []
            for client_socket in self.connected_clients[:]:
                try:
                    for block in blockchain:
                        client_socket.sendall(block.send_protocol().encode("utf-8"))
                        time.sleep(SEND_DELAY)

                    client_socket.sendall(
                        f"DIFFICULTY:{difficulty}\n".encode("utf-8")
                    )
                    time.sleep(SEND_DELAY)
                    client_socket.sendall(b"END")
                except (BrokenPipeError, ConnectionResetError, OSError):
                    clients_to_remove.append(client_socket)
                except Exception as e:
                    self.on_status_update(f"Error broadcasting: {e}\n", "error")
                    clients_to_remove.append(client_socket)

            self._remove_clients(clients_to_remove)

    def broadcast_block(self, block, difficulty):
        with self.socket_lock:
            if not self.server_socket or not self.connected_clients:
                return
                
            clients_to_remove = []
            for client_socket in self.connected_clients[:]:
                try:
                    client_socket.sendall(block.send_protocol().encode("utf-8"))
                    time.sleep(SEND_DELAY)
                    client_socket.sendall(
                        f"DIFFICULTY:{difficulty}\n".encode("utf-8")
                    )
                    time.sleep(SEND_DELAY)
                    client_socket.sendall(b"END")
                except (BrokenPipeError, ConnectionResetError, OSError):
                    clients_to_remove.append(client_socket)
                except Exception as e:
                    self.on_status_update(f"Error broadcasting block: {e}\n", "error")
                    clients_to_remove.append(client_socket)

            self._remove_clients(clients_to_remove)

    def broadcast_difficulty(self, difficulty):
        with self.socket_lock:
            if not self.server_socket or not self.connected_clients:
                return
                
            clients_to_remove = []
            for client_socket in self.connected_clients[:]:
                try:
                    client_socket.sendall(
                        f"DIFFICULTY:{difficulty}\n".encode("utf-8")
                    )
                except (BrokenPipeError, ConnectionResetError, OSError):
                    clients_to_remove.append(client_socket)

            self._remove_clients(clients_to_remove)

    def _accept_clients(self):
        if not self.server_socket:
            return
            
        self.on_status_update(
            f"Listening for clients on port {self.port}...\n", 
            "system"
        )
        
        while True:
            try:
                client_socket, client_address = self.server_socket.accept()
                with self.socket_lock:
                    self.connected_clients.append(client_socket)
                    
                self.on_status_update(
                    f"Client connected: {client_address}\n", 
                    "success"
                )

                client_thread = threading.Thread(
                    target=self._handle_new_client, 
                    args=(client_socket,)
                )
                client_thread.daemon = True
                client_thread.start()
            except Exception as e:
                self.on_status_update(f"Error accepting client: {e}\n", "error")
                break

    def _handle_new_client(self, client_socket):
        pass

    def send_initial_blockchain(self, client_socket, blockchain, difficulty):
        try:
            if blockchain:
                for block in blockchain:
                    client_socket.sendall(block.send_protocol().encode("utf-8"))
                    time.sleep(SEND_DELAY)

                client_socket.sendall(
                    f"DIFFICULTY:{difficulty}\n".encode("utf-8")
                )
                time.sleep(SEND_DELAY)
                client_socket.sendall(b"END")
        except (BrokenPipeError, ConnectionResetError, OSError):
            with self.socket_lock:
                if client_socket in self.connected_clients:
                    self.connected_clients.remove(client_socket)

    def _receive_messages(self):
        buffer = ""

        while True:
            try:
                with self.socket_lock:
                    if not self.client_socket:
                        break
                    client_sock = self.client_socket

                data = client_sock.recv(RECV_BUFFER_SIZE)

                if not data:
                    self.on_status_update(
                        "Connection closed by the server.\n", 
                        "error"
                    )
                    with self.socket_lock:
                        if self.client_socket:
                            try:
                                self.client_socket.close()
                            except:
                                pass
                            self.client_socket = None
                    break

                try:
                    buffer += data.decode("utf-8")
                except UnicodeDecodeError:
                    self.on_status_update(
                        "Received invalid data encoding.\n", 
                        "error"
                    )
                    continue

                while "END" in buffer:
                    end_index = buffer.index("END")
                    message = buffer[:end_index].strip()
                    buffer = buffer[end_index + 3:].lstrip()

                    if message:
                        self._process_message(message)

            except socket.timeout:
                continue
            except (ConnectionResetError, BrokenPipeError, OSError) as e:
                self.on_status_update(f"Connection error: {e}\n", "error")
                with self.socket_lock:
                    if self.client_socket:
                        try:
                            self.client_socket.close()
                        except:
                            pass
                        self.client_socket = None
                break
            except Exception as e:
                self.on_status_update(f"Error in receive: {e}\n", "error")
                with self.socket_lock:
                    if self.client_socket:
                        try:
                            self.client_socket.close()
                        except:
                            pass
                        self.client_socket = None
                break

    def _process_message(self, message):
        received_blocks = []
        difficulty_update = None
        lines = message.strip().split("\n")

        for line in lines:
            line = line.strip()
            if not line:
                continue

            if line.startswith("DIFFICULTY:"):
                try:
                    difficulty_update = int(line.split(":")[1])
                except (ValueError, IndexError):
                    pass
                continue

            block = Block.from_protocol(line)
            if block:
                received_blocks.append(block)

        if received_blocks or difficulty_update is not None:
            self.on_blockchain_received(received_blocks, difficulty_update)

    def _remove_clients(self, clients_to_remove):
        for client in clients_to_remove:
            if client in self.connected_clients:
                self.connected_clients.remove(client)
