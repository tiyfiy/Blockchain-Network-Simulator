import time
import threading
from block import Block
from config import (
    BLOCK_GENERATION_INTERVAL,
    DIFFICULTY_ADJUSTMENT_INTERVAL,
    MINING_DISPLAY_INTERVAL,
    MINING_SLEEP_INTERVAL,
)


class MiningManager:
    def __init__(self, node_name, network_difficulty):
        self.node_name = node_name
        self.network_difficulty = network_difficulty
        self.mining_active_event = threading.Event()
        self.mining_active_event.clear()

    def create_block(self, index, previous_hash, difficulty, output_callback):
        nonce = 0
        while self.mining_active_event.is_set():
            if not self.mining_active_event.is_set():
                break
                
            block = Block(index, previous_hash, difficulty, nonce, self.node_name)
            
            if block.is_valid_proof_of_work():
                output_callback(
                    f"{block.hash} (Difficulty: {difficulty})\n", 
                    "success"
                )
                time.sleep(1)
                return block
            else:
                if nonce % MINING_DISPLAY_INTERVAL == 0:
                    time.sleep(MINING_SLEEP_INTERVAL)
                    output_callback(
                        f"{block.hash} (Difficulty: {difficulty})\n", 
                        "error"
                    )
                nonce += 1

        return None

    def start_mining(self):
        self.mining_active_event.set()

    def stop_mining(self):
        self.mining_active_event.clear()

    def is_mining(self):
        return self.mining_active_event.is_set()


class DifficultyAdjuster:
    @staticmethod
    def adjust_difficulty(blockchain, current_difficulty, output_callback):
        if len(blockchain) < DIFFICULTY_ADJUSTMENT_INTERVAL:
            return current_difficulty

        if (
            len(blockchain) % DIFFICULTY_ADJUSTMENT_INTERVAL == 0
            and len(blockchain) >= DIFFICULTY_ADJUSTMENT_INTERVAL
        ):
            output_callback("Adjusting difficulty...\n", "system")
            
            try:
                latest_block = blockchain[-1]
                prev_adjustment_block = blockchain[-DIFFICULTY_ADJUSTMENT_INTERVAL]
            except IndexError:
                return current_difficulty
                
            time_expected = (
                BLOCK_GENERATION_INTERVAL * DIFFICULTY_ADJUSTMENT_INTERVAL
            )
            
            try:
                time_taken = time.mktime(
                    time.strptime(latest_block.timestamp, "%d/%m/%Y - %H:%M:%S")
                ) - time.mktime(
                    time.strptime(
                        prev_adjustment_block.timestamp, "%d/%m/%Y - %H:%M:%S"
                    )
                )
            except (ValueError, AttributeError):
                return current_difficulty

            new_difficulty = current_difficulty
            
            if time_taken < (time_expected / 2):
                new_difficulty = current_difficulty + 1
                output_callback(
                    f"Difficulty increased to {new_difficulty}.\n",
                    "success",
                )
            elif time_taken > (time_expected * 2):
                if current_difficulty > 1:
                    new_difficulty = current_difficulty - 1
                    output_callback(
                        f"Difficulty decreased to {new_difficulty}.\n",
                        "success",
                    )

            return new_difficulty

        return current_difficulty if blockchain else current_difficulty
