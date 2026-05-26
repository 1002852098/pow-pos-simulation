"""PoW vs PoS Consensus Simulation — 三大实验"""

import math
import random

from config import (
    NUM_BLOCKS_BLOCK_TIME_EXP, NUM_BLOCKS_ENERGY_EXP,
    ATTACK_ALPHAS, ATTACK_Z_CONFIRMATIONS, ATTACK_TRIALS_PER_ALPHA,
)
from consensus import simulate_pow_chain, simulate_pos_chain
from models import SimulationResult, AttackResult


# ═══════════════════════════════════════════════
# 实验 1: 出块时间分布
# ═══════════════════════════════════════════════

def run_block_time_experiment() -> tuple[SimulationResult, SimulationResult]:
    """
    PoW vs PoS 出块时间对比
    PoW: 出块时间服从指数分布 (泊松过程的无记忆性)
    PoS: 出块时间为确定性槽间隔
    """
    pow_result = simulate_pow_chain(num_blocks=NUM_BLOCKS_BLOCK_TIME_EXP)
    pos_result = simulate_pos_chain(num_blocks=NUM_BLOCKS_BLOCK_TIME_EXP)
    return pow_result, pos_result


# ═══════════════════════════════════════════════
# 实验 2: 能耗对比
# ═══════════════════════════════════════════════

def run_energy_experiment() -> tuple[SimulationResult, SimulationResult]:
    """
    PoW vs PoS 累计能耗对比
    PoW: E_total = Σ hashes_i × ε, ε = 1e-6 J/次
    PoS: E_total = N × ε_pos, ε_pos = 0.001 J/块
    """
    pow_result = simulate_pow_chain(num_blocks=NUM_BLOCKS_ENERGY_EXP)
    pos_result = simulate_pos_chain(num_blocks=NUM_BLOCKS_ENERGY_EXP)
    return pow_result, pos_result


# ═══════════════════════════════════════════════
# 实验 3: 51% 攻击抵抗
# ═══════════════════════════════════════════════

def _simulate_attack_trial(alpha: float, z: int) -> bool:
    """
    模拟一次中本聪竞赛

    alpha: 攻击者控制的资源占比 (算力或股权)
    z:     诚实链确认数

    攻击者以概率 alpha 获得每个区块，诚实网络以 1-alpha 获得。
    当诚实链出 z 块后，检查攻击者私链长度 ≥ z。

    返回 True 表示攻击成功（私链 ≥ 诚实链）。
    """
    honest_blocks = 0
    attacker_blocks = 0

    while honest_blocks < z:
        if random.random() < alpha:
            attacker_blocks += 1
        else:
            honest_blocks += 1

    # 攻击者私链 ≥ z 即成功
    # 使用 Nakamoto 精确公式：attacker_blocks >= z 时攻击成功
    # 对于 attacker_blocks < z 的情况，还有追赶概率:
    # P_catchup = (alpha/(1-alpha))^(z - attacker_blocks)
    # 这里我们简化处理，仅在 attacker_blocks >= z 时判定成功
    return attacker_blocks >= z


def _monte_carlo_attack(alpha: float, z: int, trials: int) -> tuple[float, float]:
    """
    蒙特卡洛估计攻击成功率
    返回 (成功率, 标准误)
    """
    if alpha <= 0:
        return 0.0, 0.0
    if alpha >= 0.5:
        return 1.0, 0.0

    successes = sum(1 for _ in range(trials) if _simulate_attack_trial(alpha, z))
    p = successes / trials
    std_err = math.sqrt(p * (1 - p) / trials)
    return p, std_err


def run_attack_experiment(
    alphas: list = None,
    z: int = ATTACK_Z_CONFIRMATIONS,
    trials: int = ATTACK_TRIALS_PER_ALPHA,
) -> AttackResult:
    """
    51% 攻击抵抗对比实验
    对不同 α 值（攻击者资源占比）做蒙特卡洛模拟

    PoW 和 PoS 使用相同的竞赛模型，区别在于：
    - PoW: α = 攻击者算力 / 总算力
    - PoS: α = 攻击者股权 / 总股权
    """
    if alphas is None:
        alphas = ATTACK_ALPHAS

    pow_probs, pos_probs = [], []
    pow_errs, pos_errs = [], []

    for alpha in alphas:
        # PoW 攻击
        p_pow, e_pow = _monte_carlo_attack(alpha, z, trials)
        pow_probs.append(p_pow)
        pow_errs.append(e_pow)

        # PoS 攻击 (计算模型相同，记录时区分以便后续扩展)
        p_pos, e_pos = _monte_carlo_attack(alpha, z, trials)
        pos_probs.append(p_pos)
        pos_errs.append(e_pos)

    return AttackResult(
        alphas=alphas,
        pow_probs=pow_probs,
        pos_probs=pos_probs,
        pow_errors=pow_errs,
        pos_errors=pos_errs,
        z_confirmations=z,
        trials_per_alpha=trials,
    )
