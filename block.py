import hashlib
import time


class Block:
    def __init__(self, index, previous_hash, difficulty, nonce=0, miner="Unknown"):
        self.index = int(index)
        self.data = f"Block {self.index}"
        self.timestamp = time.strftime("%d/%m/%Y - %H:%M:%S")
        self.previous_hash = previous_hash
        self.difficulty = int(difficulty)
        self.nonce = int(nonce)
        self.hash = self.calculate_hash()
        self.miner = miner

    def calculate_hash(self):
        value = (
            f"{self.index}{self.timestamp}{self.data}"
            f"{self.previous_hash}{self.difficulty}{self.nonce}"
        )
        return hashlib.sha256(value.encode("utf-8")).hexdigest()

    def output(self):
        return (
            f"\nIndex: {self.index}\n"
            f"Data: {self.data}\n"
            f"Timestamp: {self.timestamp}\n"
            f"Previous Hash: {self.previous_hash}\n"
            f"Hash: {self.hash}\n"
            f"Difficulty: {self.difficulty}\n"
            f"Nonce: {self.nonce}\n"
            f"Miner: {self.miner}\n"
        )

    def send_protocol(self):
        return (
            f"{self.index};{self.timestamp};{self.data};{self.previous_hash};"
            f"{self.hash};{self.difficulty};{self.nonce};{self.miner}\n"
        )

    @classmethod
    def from_protocol(cls, protocol_string):
        try:
            protocol_string = protocol_string.strip()
            if not protocol_string:
                return None
                
            fields = protocol_string.split(";")
            if len(fields) < 8:
                return None

            block = cls(
                index=int(fields[0]),
                previous_hash=fields[3],
                difficulty=int(fields[5]),
                nonce=int(fields[6]),
                miner=fields[7],
            )
            block.hash = fields[4]
            block.timestamp = fields[1]
            block.data = fields[2]
            return block
        except (ValueError, IndexError, AttributeError):
            return None

    def is_valid_proof_of_work(self):
        return self.hash.startswith("0" * self.difficulty)
