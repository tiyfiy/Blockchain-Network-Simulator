import tkinter as tk
from tkinter import ttk
import threading
import time

from config import (
    DEFAULT_DIFFICULTY,
    SYNC_INTERVAL,
    RESTART_DELAY,
)
from block import Block
from blockchain_manager import BlockchainManager
from mining import MiningManager, DifficultyAdjuster
from network import NetworkManager


class BlockchainApp(tk.Tk):
    def __init__(self):
        super().__init__()

        self.title("Blockchain Interface")
        self.geometry("800x600")

        self.blockchain_manager = BlockchainManager()
        self.network_difficulty = DEFAULT_DIFFICULTY
        self.node_name = None
        self.mining_manager = None
        
        self.network_manager = NetworkManager(
            on_blockchain_received=self._handle_blockchain_received,
            on_status_update=self._log_to_left_window
        )

        self._setup_gui()
        self._start_sync_thread()

    def _setup_gui(self):
        self.node_name_label = ttk.Label(self, text="Node name:")
        self.node_name_label.grid(row=0, column=0, padx=5, pady=5, sticky="w")

        self.node_name_entry = ttk.Entry(self)
        self.node_name_entry.grid(row=0, column=1, padx=5, pady=5, sticky="ew")

        self.connect_button = ttk.Button(
            self, text="Connect", command=self._on_connect_clicked
        )
        self.connect_button.grid(row=0, column=2, padx=5, pady=5)

        self.mine_button = ttk.Button(self, text="Mine", command=self._on_mine_clicked)
        self.mine_button.grid(row=0, column=3, padx=5, pady=5)
        self.mine_button.state(["disabled"])

        self.port_label = ttk.Label(self, text="Port:")
        self.port_label.grid(row=0, column=4, padx=5, pady=5, sticky="w")

        self.port_entry = ttk.Entry(self)
        self.port_entry.grid(row=0, column=5, padx=5, pady=5, sticky="ew")

        self.connect_port_button = ttk.Button(
            self, text="Connect Port", command=self._on_connect_port_clicked
        )
        self.connect_port_button.grid(row=0, column=6, padx=5, pady=5)

        self.status_bar = ttk.Label(
            self, text="Status: Not connected", relief=tk.SUNKEN, anchor="w"
        )
        self.status_bar.grid(
            row=1, column=0, columnspan=7, padx=5, pady=5, sticky="ew"
        )

        self._setup_output_windows()

        self.grid_columnconfigure(1, weight=1)
        self.grid_columnconfigure(5, weight=1)
        self.grid_rowconfigure(2, weight=1)

    def _setup_output_windows(self):
        self.left_window = tk.Text(self, height=10, width=50)
        self.left_window.grid(
            row=2, column=0, columnspan=3, padx=5, pady=5, sticky="nsew"
        )
        self.left_window.bind("<Key>", lambda e: "break")
        self.left_window.tag_configure("system", foreground="white")
        self.left_window.tag_configure("success", foreground="green")
        self.left_window.tag_configure("error", foreground="red")

        self.left_scrollbar = tk.Scrollbar(
            self, orient="vertical", command=self.left_window.yview
        )
        self.left_scrollbar.grid(row=2, column=3, sticky="ns")
        self.left_window.config(yscrollcommand=self.left_scrollbar.set)

        self.right_window = tk.Text(self, height=10, width=50)
        self.right_window.grid(
            row=2, column=4, columnspan=3, padx=5, pady=5, sticky="nsew"
        )
        self.right_window.bind("<Key>", lambda e: "break")
        self.right_window.tag_configure("system", foreground="blue")
        self.right_window.tag_configure("success", foreground="green")
        self.right_window.tag_configure("error", foreground="red")

    def _start_sync_thread(self):
        def sync_loop():
            while True:
                time.sleep(SYNC_INTERVAL)
                if self.blockchain_manager.get_blockchain():
                    self.network_manager.broadcast_blockchain(
                        self.blockchain_manager.get_blockchain(),
                        self.network_difficulty
                    )

        sync_thread = threading.Thread(target=sync_loop)
        sync_thread.daemon = True
        sync_thread.start()

    def _on_connect_clicked(self):
        self.connect_button.state(["disabled"])
        self.status_bar.config(text="Status: Connecting...")

        self.node_name = self.node_name_entry.get()
        self.mining_manager = MiningManager(self.node_name, self.network_difficulty)

        self._log_to_left_window(f"Node name: {self.node_name}\n", "system")

        port = self.network_manager.create_server()
        if port:
            self.status_bar.config(text=f"Status: Connected on port {port}")
            self.mine_button.state(["!disabled"])
        else:
            self.status_bar.config(text="Status: No available ports!")

    def _on_mine_clicked(self):
        def mining_process():
            while self.mining_manager and self.mining_manager.is_mining():
                self.mine_button.state(["disabled"])
                self._log_to_left_window("Mining started...\n", "system")

                if not self.mining_manager or not self.mining_manager.is_mining():
                    break

                try:
                    blockchain = self.blockchain_manager.get_blockchain()
                    
                    if not blockchain:
                        block = self.mining_manager.create_block(
                            0, "0" * 64, DEFAULT_DIFFICULTY,
                            self._log_to_right_window
                        )
                    else:
                        previous_block = self.blockchain_manager.get_last_block()
                        if not previous_block:
                            continue
                        block = self.mining_manager.create_block(
                            previous_block.index + 1,
                            previous_block.hash,
                            self.network_difficulty,
                            self._log_to_right_window
                        )

                    if block is None:
                        self._log_to_left_window(
                            "Mining stopped before block was created.\n", 
                            "error"
                        )
                    elif self.blockchain_manager.validate_chain(
                        blockchain + [block], 
                        verbose=False
                    ):
                        if not self.mining_manager or not self.mining_manager.is_mining():
                            break

                        self.blockchain_manager.add_block(block)
                        self._log_to_left_window(block.output(), "success")
                        self._update_blockchain_display()

                        self.network_manager.broadcast_block(
                            block, 
                            self.network_difficulty
                        )

                        self._adjust_difficulty()
                    else:
                        self._log_to_left_window(
                            "Failed to append mined block due to invalid state.\n",
                            "error"
                        )
                except Exception as e:
                    self._log_to_left_window(
                        f"An error occurred in mining: {e}\n", 
                        "error"
                    )

        if self.mining_manager:
            self.mining_manager.start_mining()
        mining_thread = threading.Thread(target=mining_process)
        mining_thread.daemon = True
        mining_thread.start()

    def _on_connect_port_clicked(self):
        try:
            port = int(self.port_entry.get())
        except ValueError:
            self.status_bar.config(text="Status: Invalid port number!")
            self._log_to_left_window("Invalid port number.\n", "error")
            return

        self.status_bar.config(text=f"Status: Connecting to port {port}...")
        self._log_to_left_window(f"Connecting to port {port}...\n", "system")

        if self.network_manager.connect_to_peer(port):
            self.status_bar.config(text=f"Status: Connected to port {port}")
            self.mine_button.state(["!disabled"])
            self._log_to_left_window("Connected to server.\n", "success")
        else:
            self.status_bar.config(text="Status: Connection failed!")

    def _handle_blockchain_received(self, received_blocks, difficulty_update):
        if not received_blocks and difficulty_update is None:
            return

        was_mining = self.mining_manager and self.mining_manager.is_mining()
        if was_mining and self.mining_manager:
            self.mining_manager.stop_mining()
            self._log_to_left_window("Mining stopped.\n", "system")

        if (
            difficulty_update is not None
            and difficulty_update != self.network_difficulty
        ):
            self.network_difficulty = difficulty_update
            self._log_to_left_window(
                f"Updated difficulty to {self.network_difficulty}.\n",
                "success"
            )

        if received_blocks:
            if self.blockchain_manager.should_replace_chain(received_blocks):
                if self.blockchain_manager.validate_chain(
                    received_blocks,
                    verbose=False
                ):
                    self.blockchain_manager.set_blockchain(received_blocks.copy())
                    self._log_to_left_window(
                        f"Blockchain updated from peer (length: {len(received_blocks)}).\n",
                        "success"
                    )
                    self._update_blockchain_display()
                    self.network_manager.broadcast_blockchain(
                        self.blockchain_manager.get_blockchain(),
                        self.network_difficulty
                    )
                else:
                    self._log_to_left_window(
                        "Received blockchain is invalid.\n", 
                        "error"
                    )
            else:
                received_cumulative = self.blockchain_manager.calculate_cumulative_difficulty(
                    received_blocks
                )
                current_cumulative = self.blockchain_manager.calculate_cumulative_difficulty()
                self._log_to_left_window(
                    f"Received blockchain has lower cumulative difficulty "
                    f"(received: {received_cumulative}, current: {current_cumulative}).\n",
                    "error"
                )

        if was_mining:
            time.sleep(RESTART_DELAY)
            self._on_mine_clicked()

    def _adjust_difficulty(self):
        new_difficulty = DifficultyAdjuster.adjust_difficulty(
            self.blockchain_manager.get_blockchain(),
            self.network_difficulty,
            self._log_to_left_window
        )
        
        if new_difficulty != self.network_difficulty:
            self.network_difficulty = new_difficulty
            self.network_manager.broadcast_difficulty(self.network_difficulty)

    def _update_blockchain_display(self):
        self.left_window.delete(1.0, tk.END)
        for block in self.blockchain_manager.get_blockchain():
            self.left_window.insert("end", block.output(), "system")
        self.left_window.see(tk.END)

    def _log_to_left_window(self, message, tag):
        self.left_window.insert("end", message, tag)
        self.left_window.see(tk.END)

    def _log_to_right_window(self, message, tag):
        self.right_window.insert("end", message, tag)
        self.right_window.see(tk.END)
