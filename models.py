"""PoW vs PoS Consensus Simulation — 核心数据结构"""

import hashlib
import json
from dataclasses import dataclass, field
from time import time
from typing import Optional


@dataclass
class Block:
    """区块链区块"""
    index: int
    previous_hash: str
    timestamp: float
    transactions: list
    nonce: int
    miner_id: str
    consensus: str          # "pow" or "pos"
    hash: str = ""

    def compute_hash(self) -> str:
        """计算 SHA-256 区块哈希"""
        header = json.dumps({
            "index": self.index,
            "previous_hash": self.previous_hash,
            "timestamp": self.timestamp,
            "transactions": self.transactions,
            "nonce": self.nonce,
            "miner_id": self.miner_id,
        }, sort_keys=True).encode()
        return hashlib.sha256(header).hexdigest()

    @staticmethod
    def genesis(consensus: str = "pow") -> "Block":
        """创建创世区块 (index=0, 无前一哈希)"""
        block = Block(
            index=0,
            previous_hash="0" * 64,
            timestamp=time(),
            transactions=["genesis"],
            nonce=0,
            miner_id="genesis",
            consensus=consensus,
        )
        block.hash = block.compute_hash()
        return block

    def __repr__(self) -> str:
        return (f"Block({self.index}, miner={self.miner_id}, "
                f"hash={self.hash[:12]}..., nonce={self.nonce})")


@dataclass
class EnergyAccount:
    """能耗追踪"""
    total_hashes: int = 0
    total_energy_joules: float = 0.0
    block_energy_log: list = field(default_factory=list)  # [(block_index, cumulative_energy), ...]

    def record_block(self, block_index: int, hashes: int, joules: float) -> None:
        self.total_hashes += hashes
        self.total_energy_joules += joules
        self.block_energy_log.append((block_index, self.total_energy_joules))


@dataclass
class SimulationResult:
    """单次模拟结果"""
    consensus_type: str
    blocks: list         # list[Block]
    block_times: list    # 相邻区块的时间差 (秒)
    energy: EnergyAccount
    parameters: dict = field(default_factory=dict)


@dataclass
class AttackResult:
    """51% 攻击实验结果"""
    alphas: list          # 攻击者资源占比列表
    pow_probs: list       # PoW 攻击成功率列表
    pos_probs: list       # PoS 攻击成功率列表
    pow_errors: list      # PoW 标准误列表
    pos_errors: list      # PoS 标准误列表
    z_confirmations: int
    trials_per_alpha: int
