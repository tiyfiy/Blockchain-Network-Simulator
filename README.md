# Blockchain Network Simulator

A peer-to-peer blockchain implementation with a graphical interface, featuring proof-of-work mining, dynamic difficulty adjustment, and real-time network synchronization.

![Python Version](https://img.shields.io/badge/python-3.8+-blue.svg)
![License](https://img.shields.io/badge/license-MIT-green.svg)

## Overview

This project implements a distributed blockchain network where multiple nodes can connect, mine blocks, and maintain consensus through the longest chain rule. Built with Python and Tkinter, it provides an intuitive interface for interacting with the blockchain while demonstrating core distributed systems concepts.

## Features

- **Proof-of-Work Mining**: SHA-256 based mining with configurable difficulty
- **Dynamic Difficulty Adjustment**: Automatic adjustment based on block generation time
- **Peer-to-Peer Network**: Socket-based communication between nodes
- **Chain Validation**: Comprehensive blockchain validation with cumulative difficulty comparison
- **Real-time Synchronization**: Automatic blockchain synchronization across network peers
- **Multi-threaded Architecture**: Non-blocking mining and network operations
- **Interactive GUI**: Visual feedback for mining progress and network status

## Architecture

The project follows a modular architecture with clear separation of concerns:

```
├── main.py                  # Application entry point
├── gui.py                   # User interface and event handlers
├── blockchain_manager.py    # Chain validation and consensus logic
├── mining.py                # Mining operations and difficulty adjustment
├── network.py               # P2P communication and broadcasting
├── block.py                 # Block data structure
└── config.py                # Configuration constants
```

## Getting Started

### Prerequisites

- Python 3.8 or higher
- No external dependencies required (uses standard library only)

### Installation

1. Clone the repository:

```bash
git clone <repository-url>
cd blockchain
```

2. Run the application:

```bash
python main.py
```

### Usage

1. **Start a Node**:
   - Enter a node name
   - Click "Connect" to start listening for peers

2. **Connect to Network**:
   - Enter a peer's port number (29170-29179)
   - Click "Connect Port" to join their network

3. **Mine Blocks**:
   - Click "Mine" to start mining
   - Mining runs in the background with progress updates
   - The chain automatically syncs with peers

4. **Monitor Activity**:
   - Left panel: Blockchain state and system messages
   - Right panel: Mining progress and hash attempts

## Configuration

Key parameters can be adjusted in [config.py](config.py):

| Parameter                   | Default | Description                               |
| --------------------------- | ------- | ----------------------------------------- |
| `DEFAULT_DIFFICULTY`        | 4       | Initial mining difficulty (leading zeros) |
| `BLOCK_GENERATION_INTERVAL` | 10s     | Target time between blocks                |
| `SYNC_INTERVAL`             | 20s     | Blockchain broadcast frequency            |
| `PORT_RANGE_START`          | 29170   | First port for node listening             |
| `PORT_RANGE_END`            | 29180   | Last port for node listening              |

## How It Works

### Mining Process

1. Node retrieves the latest block from the chain
2. Creates a new block with incremented index
3. Searches for a nonce that produces a hash meeting difficulty requirements
4. Validates the new block against the current chain
5. Broadcasts the mined block to all connected peers

### Consensus Mechanism

The network uses the **longest chain rule** with cumulative difficulty:

- Incoming chains are validated for structural integrity
- Cumulative difficulty is calculated for both chains
- The chain with higher cumulative work replaces the local chain
- All nodes converge on the same chain through periodic synchronization

### Difficulty Adjustment

Difficulty automatically adjusts every 10 blocks:

- If blocks are mined too quickly → difficulty increases
- If blocks are mined too slowly → difficulty decreases
- Minimum difficulty is 1 to prevent stalling

## Technical Details

### Block Structure

```python
{
    "index": int,
    "data": str,
    "timestamp": str,
    "previous_hash": str,
    "hash": str,
    "difficulty": int,
    "nonce": int,
    "miner": str
}
```

### Network Protocol

Messages are transmitted over TCP sockets using a custom text-based protocol:

- `BLOCK:<data>` - Block transmission
- `DIFFICULTY:<value>` - Difficulty update
- `END` - Message terminator

## Project Context

This project was developed as part of a parallel and distributed computing course, demonstrating:

- Concurrent programming with threading
- Distributed consensus algorithms
- Network programming with sockets
- Real-time system synchronization

## Future Enhancements

- [ ] Persistent storage (database integration)
- [ ] Transaction support
- [ ] Enhanced security features
- [ ] Network discovery protocol
- [ ] Performance metrics dashboard
- [ ] REST API for programmatic access

## License

This project is open source and available under the MIT License.

## Author

Developed as an academic project exploring distributed systems and blockchain technology.

---

**Note**: This is an educational implementation designed to demonstrate blockchain concepts. It is not intended for production use or handling real cryptocurrency transactions.
