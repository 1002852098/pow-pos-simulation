"""PoW vs PoS Consensus Simulation — 全局参数配置"""

import random

# ── 随机种子 (保证实验可复现) ──
RANDOM_SEED = 42

# ── 通用参数 ──
NUM_BLOCKS_BLOCK_TIME_EXP = 500   # 出块时间实验的区块数
NUM_BLOCKS_ENERGY_EXP = 200       # 能耗实验的区块数
BLOCK_INTERVAL_TARGET_S = 10.0    # 目标平均出块间隔 (秒)

# ── PoW 参数 ──
POW_TARGET_BITS = 20              # 难度: 预期哈希次数 = 2^target_bits (≈ 1,048,576)
POW_NUM_MINERS = 10               # 竞争矿工数
POW_HASH_RATE_TOTAL = 100_000     # 全网总算力 (H/s)
POW_HASH_RATE_PER_MINER = POW_HASH_RATE_TOTAL // POW_NUM_MINERS  # 每矿工 10,000 H/s
POW_ENERGY_PER_HASH_J = 1e-6      # 每次 SHA-256 哈希能耗 (焦耳)

# ── PoS 参数 ──
POS_NUM_VALIDATORS = 10           # 验证者数量
POS_TOTAL_STAKE = 1_000_000       # 总质押量
POS_SLOT_DURATION_S = BLOCK_INTERVAL_TARGET_S  # 槽位时长 = 10s
POS_ENERGY_PER_BLOCK_J = 0.001    # 每块能耗 (焦耳, 仅签名+验证)
POS_MIN_STAKE = 10_000            # 最低质押门槛

# ── 51% 攻击实验参数 ──
ATTACK_ALPHAS = [0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.35, 0.40, 0.45, 0.49]
ATTACK_Z_CONFIRMATIONS = 6        # 需要克服的确认数
ATTACK_TRIALS_PER_ALPHA = 5000    # 每个 α 值的蒙特卡洛次数


def set_seed():
    """初始化随机种子，保证实验可复现"""
    random.seed(RANDOM_SEED)
