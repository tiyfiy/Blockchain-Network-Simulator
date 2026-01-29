import time
from config import TIME_TOLERANCE


class BlockchainManager:
    def __init__(self):
        self.blockchain = []

    def get_blockchain(self):
        return self.blockchain

    def set_blockchain(self, blockchain):
        self.blockchain = blockchain

    def add_block(self, block):
        self.blockchain.append(block)

    def get_last_block(self):
        return self.blockchain[-1] if self.blockchain else None

    def calculate_cumulative_difficulty(self, blockchain=None):
        if blockchain is None:
            blockchain = self.blockchain
        return sum(2**block.difficulty for block in blockchain) if blockchain else 0

    def validate_chain(self, blockchain=None, verbose=True, output_callback=None):
        if blockchain is None:
            blockchain = self.blockchain

        if not blockchain:
            return True

        current_time = time.time()

        if verbose and output_callback:
            output_callback(
                f"Validating blockchain (length: {len(blockchain)})...\n",
                "system"
            )

        genesis = blockchain[0]
        if genesis.index != 0:
            if verbose and output_callback:
                output_callback(
                    f"Genesis block has invalid index: {genesis.index}\n",
                    "error"
                )
            return False

        if not genesis.is_valid_proof_of_work():
            if verbose and output_callback:
                output_callback(
                    "Genesis block does not meet difficulty requirement!\n",
                    "error"
                )
            return False

        for i in range(1, len(blockchain)):
            current_block = blockchain[i]
            previous_block = blockchain[i - 1]

            if current_block.index != previous_block.index + 1:
                if verbose and output_callback:
                    output_callback(
                        f"Block {current_block.index} has invalid index!\n",
                        "error"
                    )
                return False

            if current_block.previous_hash != previous_block.hash:
                if verbose and output_callback:
                    output_callback(
                        f"Block {current_block.index} has invalid previous hash!\n",
                        "error"
                    )
                return False

            if current_block.calculate_hash() != current_block.hash:
                if verbose and output_callback:
                    output_callback(
                        f"Block {current_block.index} has invalid hash!\n",
                        "error"
                    )
                return False

            if not current_block.is_valid_proof_of_work():
                if verbose and output_callback:
                    output_callback(
                        f"Block {current_block.index} does not meet difficulty requirement!\n",
                        "error"
                    )
                return False

            if not self._validate_timestamps(
                current_block, previous_block, current_time, verbose, output_callback
            ):
                return False

        if verbose and output_callback:
            output_callback("Blockchain is valid.\n", "success")
        return True

    def _validate_timestamps(
        self, current_block, previous_block, current_time, verbose, output_callback
    ):
        try:
            block_time = time.mktime(
                time.strptime(current_block.timestamp, "%d/%m/%Y - %H:%M:%S")
            )
            if block_time > current_time + TIME_TOLERANCE:
                if verbose and output_callback:
                    output_callback(
                        f"Block {current_block.index} has invalid timestamp (future)!\n",
                        "error"
                    )
                return False

            previous_block_time = time.mktime(
                time.strptime(previous_block.timestamp, "%d/%m/%Y - %H:%M:%S")
            )
            if block_time < previous_block_time - TIME_TOLERANCE:
                if verbose and output_callback:
                    output_callback(
                        f"Block {current_block.index} has a timestamp too far in the past!\n",
                        "error"
                    )
                return False
        except ValueError:
            if verbose and output_callback:
                output_callback(
                    f"Block {current_block.index} has invalid timestamp format!\n",
                    "error"
                )
            return False

        return True

    def should_replace_chain(self, new_blockchain):
        new_cumulative_difficulty = self.calculate_cumulative_difficulty(new_blockchain)
        current_cumulative_difficulty = self.calculate_cumulative_difficulty()

        if new_cumulative_difficulty > current_cumulative_difficulty:
            return True
        elif new_cumulative_difficulty == current_cumulative_difficulty:
            return len(new_blockchain) > len(self.blockchain)
        return False
