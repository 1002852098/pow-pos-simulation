"""
PoW vs PoS 共识机制对比分析 — 主入口

运行: python main.py
输出: outputs/ 目录下 3 张 PNG 图表

1. energy_comparison.png      — 能耗对比曲线
2. block_time_comparison.png  — 出块时间分布
3. security_threshold.png     — 51% 攻击安全阈值
"""

import os
import sys
import time

from config import set_seed, POW_TARGET_BITS, POS_SLOT_DURATION_S
from experiments import run_block_time_experiment, run_energy_experiment, run_attack_experiment
from visualize import (
    plot_energy_comparison,
    plot_block_time_comparison,
    plot_security_threshold,
)


def main():
    set_seed()

    print("=" * 60)
    print("  PoW vs PoS 共识机制对比分析 — 模拟实验")
    print("=" * 60)
    print(f"  PoW 难度: target_bits={POW_TARGET_BITS} "
          f"(预期 2^{POW_TARGET_BITS} ≈ {2**POW_TARGET_BITS:,} 次哈希/块)")
    print(f"  PoS 槽位: {POS_SLOT_DURATION_S}s")
    print()

    t_start = time.time()

    # ── 实验 1: 出块时间 ──
    print("[1/3] 模拟出块时间分布...")
    pow_bt, pos_bt = run_block_time_experiment()
    print(f"      PoW: {len(pow_bt.block_times)} 块, "
          f"平均出块 {sum(pow_bt.block_times)/len(pow_bt.block_times):.2f}s, "
          f"标准差 {__import__('numpy').std(pow_bt.block_times):.2f}s")
    print(f"      PoS: {len(pos_bt.block_times)} 块, "
          f"固定间隔 {sum(pos_bt.block_times)/len(pos_bt.block_times):.2f}s")
    plot_block_time_comparison(pow_bt, pos_bt)

    # ── 实验 2: 能耗 ──
    print("[2/3] 模拟能耗...")
    pow_en, pos_en = run_energy_experiment()
    ratio = pow_en.energy.total_energy_joules / pos_en.energy.total_energy_joules
    print(f"      PoW 累计能耗: {pow_en.energy.total_energy_joules:.2f} J")
    print(f"      PoS 累计能耗: {pos_en.energy.total_energy_joules:.2f} J")
    print(f"      能耗比值 PoW/PoS: {ratio:,.0f}x")
    plot_energy_comparison(pow_en, pos_en)

    # ── 实验 3: 51% 攻击 ──
    print("[3/3] 模拟 51% 攻击抵抗 (蒙特卡洛)...")
    attack_result = run_attack_experiment()
    # 输出关键数据点
    for alpha, p_pow, p_pos in zip(attack_result.alphas,
                                    attack_result.pow_probs,
                                    attack_result.pos_probs):
        if alpha in (0.10, 0.25, 0.40, 0.49):
            print(f"      α={alpha:.2f}: PoW 成功率={p_pow:.4f}, PoS 成功率={p_pos:.4f}")
    plot_security_threshold(attack_result)

    elapsed = time.time() - t_start
    print()
    print(f"  全部实验完成, 总耗时 {elapsed:.1f}s")
    print(f"  输出目录: {os.path.abspath('outputs')}/")
    print("=" * 60)


if __name__ == "__main__":
    main()
