"""PoW vs PoS Consensus Simulation — 共识引擎"""

import random
import math
from time import time
from typing import Optional

from config import (
    POW_TARGET_BITS, POW_NUM_MINERS, POW_HASH_RATE_PER_MINER,
    POW_ENERGY_PER_HASH_J, POS_NUM_VALIDATORS, POS_TOTAL_STAKE,
    POS_SLOT_DURATION_S, POS_ENERGY_PER_BLOCK_J, POS_MIN_STAKE,
)
from models import Block, EnergyAccount, SimulationResult


# ═══════════════════════════════════════════════
# PoW — 工作量证明
# ═══════════════════════════════════════════════

class PowMiner:
    """PoW 矿工节点"""

    def __init__(self, node_id: str, hash_rate_hz: float, target_bits: int):
        self.node_id = node_id
        self.hash_rate_hz = hash_rate_hz
        self.target_bits = target_bits
        self.energy_per_hash = POW_ENERGY_PER_HASH_J

    @property
    def success_probability(self) -> float:
        """每次哈希找到有效 nonce 的概率"""
        return 1.0 / (2 ** self.target_bits)

    def simulate_mining(self, prev_block: Block, start_time: float) -> tuple[Block, int, float]:
        """
        模拟挖矿过程 → 返回 (新区块, 哈希次数, 能耗焦耳)
        使用几何分布采样，避免实际计算数百万次 SHA-256
        """
        p = self.success_probability
        hashes = _geometric_sample(p)
        elapsed = hashes / self.hash_rate_hz
        energy_joules = hashes * self.energy_per_hash

        # 生成一批模拟交易
        tx_count = random.randint(5, 20)
        transactions = [f"tx_pow_{prev_block.index + 1}_{i:04d}" for i in range(tx_count)]

        block = Block(
            index=prev_block.index + 1,
            previous_hash=prev_block.hash,
            timestamp=start_time + elapsed,
            transactions=transactions,
            nonce=hashes,
            miner_id=self.node_id,
            consensus="pow",
        )
        block.hash = block.compute_hash()
        return block, hashes, energy_joules


def simulate_pow_chain(
    num_blocks: int,
    num_miners: int = POW_NUM_MINERS,
    hash_rate_per_miner: float = POW_HASH_RATE_PER_MINER,
    target_bits: int = POW_TARGET_BITS,
) -> SimulationResult:
    """
    模拟 PoW 区块链生成
    所有矿工并行竞争，每次出块取哈希次数最少者（最快找到 nonce）
    """
    miners = [PowMiner(f"miner_{i}", hash_rate_per_miner, target_bits) for i in range(num_miners)]
    energy = EnergyAccount()

    genesis = Block.genesis("pow")
    blocks = [genesis]
    block_times = []

    last_time = genesis.timestamp

    for _ in range(num_blocks):
        prev = blocks[-1]
        start_time = last_time

        # 所有矿工竞争 → 赢家 = 几何采样值最小（最快挖到）
        best_block = None
        best_hashes = float("inf")
        best_energy = 0.0
        best_miner = None

        for miner in miners:
            # 每个矿工独立采样，取开销最小的作为胜出者
            # 等价于: 所有矿工同时开始挖，先找到 nonce 者获胜
            p = miner.success_probability
            hashes = _geometric_sample(p)
            if hashes < best_hashes:
                best_hashes = hashes
                best_miner = miner

        # 胜出矿工构建区块
        best_block, actual_hashes, block_energy = best_miner.simulate_mining(prev, start_time)
        best_block.timestamp = last_time + best_hashes / best_miner.hash_rate_hz
        best_block.nonce = best_hashes
        best_block.hash = best_block.compute_hash()

        blocks.append(best_block)
        elapsed = best_block.timestamp - last_time
        block_times.append(elapsed)
        energy.record_block(best_block.index, best_hashes, block_energy)
        last_time = best_block.timestamp

    return SimulationResult(
        consensus_type="pow",
        blocks=blocks,
        block_times=block_times,
        energy=energy,
        parameters={
            "num_miners": num_miners,
            "hash_rate_per_miner": hash_rate_per_miner,
            "total_hash_rate": num_miners * hash_rate_per_miner,
            "target_bits": target_bits,
            "expected_hashes_per_block": 2 ** target_bits,
            "energy_per_hash_j": POW_ENERGY_PER_HASH_J,
        },
    )


# ═══════════════════════════════════════════════
# PoS — 权益证明
# ═══════════════════════════════════════════════

class PosValidator:
    """PoS 验证者节点"""

    def __init__(self, node_id: str, stake: float):
        self.node_id = node_id
        self.stake = stake

    def propose_block(self, prev_block: Block, slot_time: float) -> Block:
        """在指定槽位时间创建区块"""
        tx_count = random.randint(5, 20)
        transactions = [f"tx_pos_{prev_block.index + 1}_{i:04d}" for i in range(tx_count)]

        block = Block(
            index=prev_block.index + 1,
            previous_hash=prev_block.hash,
            timestamp=slot_time,
            transactions=transactions,
            nonce=0,
            miner_id=self.node_id,
            consensus="pos",
        )
        block.hash = block.compute_hash()
        return block


def _build_validators(num: int, total_stake: float, distribution: str = "uniform") -> list[PosValidator]:
    """创建验证者池，支持均匀或偏态质押分布"""
    validators = []
    if distribution == "uniform":
        stake_each = total_stake / num
        for i in range(num):
            validators.append(PosValidator(f"validator_{i}", stake_each))
    elif distribution == "skewed":
        # 幂律分布: stake ~ rank^(-1.5)
        raw = [1.0 / ((i + 1) ** 1.5) for i in range(num)]
        total_raw = sum(raw)
        for i in range(num):
            stake = (raw[i] / total_raw) * total_stake
            if stake >= POS_MIN_STAKE:
                validators.append(PosValidator(f"validator_{i}", stake))
    else:
        raise ValueError(f"Unknown distribution: {distribution}")
    return validators


def _select_validator(validators: list[PosValidator]) -> PosValidator:
    """按股权比例加权随机选择出块验证者"""
    total = sum(v.stake for v in validators)
    r = random.uniform(0, total)
    cumulative = 0
    for v in validators:
        cumulative += v.stake
        if r <= cumulative:
            return v
    return validators[-1]  # 浮点精度兜底


def simulate_pos_chain(
    num_blocks: int,
    num_validators: int = POS_NUM_VALIDATORS,
    total_stake: float = POS_TOTAL_STAKE,
    slot_duration: float = POS_SLOT_DURATION_S,
    stake_distribution: str = "uniform",
) -> SimulationResult:
    """
    模拟 PoS 区块链生成
    每槽位选一个验证者出块，出块时间为固定槽间隔
    """
    validators = _build_validators(num_validators, total_stake, stake_distribution)
    energy = EnergyAccount()

    genesis = Block.genesis("pos")
    blocks = [genesis]
    block_times = []

    last_time = genesis.timestamp

    for slot in range(1, num_blocks + 1):
        prev = blocks[-1]
        slot_time = last_time + slot_duration

        selected = _select_validator(validators)
        block = selected.propose_block(prev, slot_time)
        blocks.append(block)

        elapsed = slot_duration
        block_times.append(elapsed)
        energy.record_block(block.index, 0, POS_ENERGY_PER_BLOCK_J)
        last_time = slot_time

    return SimulationResult(
        consensus_type="pos",
        blocks=blocks,
        block_times=block_times,
        energy=energy,
        parameters={
            "num_validators": num_validators,
            "total_stake": total_stake,
            "slot_duration": slot_duration,
            "stake_distribution": stake_distribution,
            "energy_per_block_j": POS_ENERGY_PER_BLOCK_J,
        },
    )


# ═══════════════════════════════════════════════
# 工具函数
# ═══════════════════════════════════════════════

def _geometric_sample(p: float) -> int:
    """
    从几何分布 Geom(p) 采样，返回首次成功前的尝试次数 (≥1)
    用逆变换法: X = ceil(log(1-U) / log(1-p))
    """
    if p <= 0 or p >= 1:
        raise ValueError(f"p must be in (0, 1), got {p}")
    u = random.random()
    return max(1, int(math.ceil(math.log(1 - u) / math.log(1 - p))))
