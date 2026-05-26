"""PoW vs PoS Consensus Simulation — 可视化输出"""

import os
import matplotlib
matplotlib.use("Agg")  # 非交互式后端，无需 GUI
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
import numpy as np

from models import SimulationResult, AttackResult

OUTPUT_DIR = "outputs"
os.makedirs(OUTPUT_DIR, exist_ok=True)

# ── 中文字体 ──
_matplotlib_config_done = False


def _configure_matplotlib():
    """配置 matplotlib 中文字体 (仅执行一次)"""
    global _matplotlib_config_done
    if _matplotlib_config_done:
        return
    import matplotlib.font_manager as fm
    # 优先微软雅黑，回退到 SimHei
    for font_name in ["Microsoft YaHei", "SimHei", "KaiTi"]:
        available = {f.name for f in fm.fontManager.ttflist}
        if font_name in available:
            plt.rcParams["font.sans-serif"] = [font_name, "DejaVu Sans"]
            plt.rcParams["axes.unicode_minus"] = False
            break
    _matplotlib_config_done = True


# ── 全局样式 ──
_configure_matplotlib()
plt.rcParams.update({
    "figure.dpi": 150,
    "savefig.dpi": 300,
    "savefig.bbox": "tight",
    "font.size": 12,
    "axes.titlesize": 14,
    "axes.labelsize": 12,
    "legend.fontsize": 10,
    "figure.facecolor": "white",
})

POW_COLOR = "#E74C3C"
POS_COLOR = "#2ECC71"


# ═══════════════════════════════════════════════
# 图 1: 能耗对比
# ═══════════════════════════════════════════════

def plot_energy_comparison(pow_result: SimulationResult, pos_result: SimulationResult):
    """绘制 PoW vs PoS 累计能耗曲线"""
    fig, axes = plt.subplots(1, 2, figsize=(14, 5))

    # ── 左图: 线性坐标 ──
    ax = axes[0]
    _plot_energy_curve(ax, pow_result, POW_COLOR, "PoW (工作量证明)", scale="linear")
    _plot_energy_curve(ax, pos_result, POS_COLOR, "PoS (权益证明)", scale="linear")
    ax.set_title("累计能耗 (线性坐标)")
    ax.set_xlabel("区块编号")
    ax.set_ylabel("累计能耗 (J)")
    ax.legend(loc="upper left")
    ax.grid(True, alpha=0.3)

    # ── 右图: 对数坐标 (体现数量级差异) ──
    ax2 = axes[1]
    _plot_energy_curve(ax2, pow_result, POW_COLOR, "PoW (工作量证明)", scale="log")
    _plot_energy_curve(ax2, pos_result, POS_COLOR, "PoS (权益证明)", scale="log")
    ax2.set_title("累计能耗 (对数坐标)")
    ax2.set_xlabel("区块编号")
    ax2.set_ylabel("累计能耗 (J, log scale)")
    ax2.legend(loc="upper left")
    ax2.grid(True, alpha=0.3)

    # 标注最终值
    pow_final = pow_result.energy.total_energy_joules
    pos_final = pos_result.energy.total_energy_joules
    ratio = pow_final / pos_final if pos_final > 0 else float("inf")
    fig.suptitle(f"能耗对比: PoW vs PoS (最终比值 ≈ {ratio:.0f}x)", fontsize=14, fontweight="bold")

    path = os.path.join(OUTPUT_DIR, "energy_comparison.png")
    fig.savefig(path)
    plt.close(fig)
    print(f"      [OK] {path}")


def _plot_energy_curve(ax, result, color, label, scale="linear"):
    """在指定轴上绘制能耗曲线"""
    if not result.energy.block_energy_log:
        return
    block_nums = [entry[0] for entry in result.energy.block_energy_log]
    cum_energy = [entry[1] for entry in result.energy.block_energy_log]
    if scale == "log":
        cum_energy = [max(e, 1e-12) for e in cum_energy]  # 避免 log(0)
        ax.set_yscale("log")
    ax.plot(block_nums, cum_energy, color=color, linewidth=2, label=label, alpha=0.85)
    ax.fill_between(block_nums, 0, cum_energy, color=color, alpha=0.08)


# ═══════════════════════════════════════════════
# 图 2: 出块时间分布
# ═══════════════════════════════════════════════

def plot_block_time_comparison(pow_result: SimulationResult, pos_result: SimulationResult):
    """绘制 PoW vs PoS 出块时间分布直方图"""
    fig, axes = plt.subplots(1, 2, figsize=(14, 5))

    pow_times = pow_result.block_times
    pos_times = pos_result.block_times

    # ── 左图: PoW ──
    ax = axes[0]
    ax.hist(pow_times, bins=40, color=POW_COLOR, alpha=0.6, edgecolor="white", density=True)
    # 叠加理论指数分布 PDF
    if pow_times:
        mean_t = np.mean(pow_times)
        x_vals = np.linspace(0, max(pow_times), 200)
        lambda_val = 1.0 / mean_t
        pdf_vals = lambda_val * np.exp(-lambda_val * x_vals)
        ax.plot(x_vals, pdf_vals, color="darkred", linewidth=2, label=f"理论 Exp(λ={lambda_val:.3f})")
    ax.axvline(np.mean(pow_times), color="darkred", linestyle="--", linewidth=1.5,
               label=f"均值 = {np.mean(pow_times):.2f}s")
    ax.set_title(f"PoW 出块时间分布 (std={np.std(pow_times):.2f}s)")
    ax.set_xlabel("出块时间 (秒)")
    ax.set_ylabel("概率密度")
    ax.legend(loc="upper right")
    ax.grid(True, alpha=0.3)

    # ── 右图: PoS ──
    ax2 = axes[1]
    ax2.hist(pos_times, bins=20, color=POS_COLOR, alpha=0.6, edgecolor="white", density=True)
    ax2.axvline(np.mean(pos_times), color="darkgreen", linestyle="--", linewidth=1.5,
                label=f"固定槽间隔 = {np.mean(pos_times):.2f}s")
    ax2.set_title(f"PoS 出块时间分布 (确定性)")
    ax2.set_xlabel("出块时间 (秒)")
    ax2.set_ylabel("概率密度")
    ax2.legend(loc="upper right")
    ax2.grid(True, alpha=0.3)

    fig.suptitle("出块时间分布对比: PoW (指数分布) vs PoS (固定槽位)", fontsize=14, fontweight="bold")

    path = os.path.join(OUTPUT_DIR, "block_time_comparison.png")
    fig.savefig(path)
    plt.close(fig)
    print(f"      [OK] {path}")


# ═══════════════════════════════════════════════
# 图 3: 安全阈值
# ═══════════════════════════════════════════════

def plot_security_threshold(attack_result: AttackResult):
    """绘制 51% 攻击抵抗安全性曲线"""
    fig, ax = plt.subplots(figsize=(8, 6))

    alphas = np.array(attack_result.alphas)
    pow_probs = np.array(attack_result.pow_probs)
    pos_probs = np.array(attack_result.pos_probs)
    pow_errs = np.array(attack_result.pow_errors)
    pos_errs = np.array(attack_result.pos_errors)

    # PoW 曲线
    ax.errorbar(alphas, pow_probs, yerr=1.96 * pow_errs,
                fmt="o-", color=POW_COLOR, capsize=3, markersize=6,
                linewidth=2, label="PoW (工作量证明)", alpha=0.85)

    # PoS 曲线
    ax.errorbar(alphas, pos_probs, yerr=1.96 * pos_errs,
                fmt="s--", color=POS_COLOR, capsize=3, markersize=6,
                linewidth=2, label="PoS (权益证明)", alpha=0.85)

    # 参考线
    ax.axhline(0.5, color="gray", linestyle=":", linewidth=1.5, alpha=0.7)
    ax.axvline(0.5, color="gray", linestyle=":", linewidth=1.5, alpha=0.7)
    ax.annotate("多数阈值 (50%)", xy=(0.50, 0.52), xytext=(0.42, 0.65),
                arrowprops=dict(arrowstyle="->", color="gray", alpha=0.7),
                fontsize=10, color="gray")

    ax.set_xlim(0, 0.55)
    ax.set_ylim(-0.02, 1.05)
    ax.set_xlabel("攻击者资源占比 α (算力或股权)")
    ax.set_ylabel("攻击成功率")
    ax.set_title(f"51% 攻击抵抗: 成功率 vs 攻击资源占比 (z={attack_result.z_confirmations} 确认)")
    ax.legend(loc="upper left")
    ax.grid(True, alpha=0.3)

    # 文本说明
    textstr = (f"蒙特卡洛模拟\n"
               f"每点 {attack_result.trials_per_alpha} 次试验\n"
               f"误差线 = 95% 置信区间\n"
               f"确认数 z = {attack_result.z_confirmations}")
    ax.text(0.78, 0.15, textstr, transform=ax.transAxes, fontsize=9,
            verticalalignment="bottom", horizontalalignment="left",
            bbox=dict(boxstyle="round", facecolor="wheat", alpha=0.3))

    fig.tight_layout()
    path = os.path.join(OUTPUT_DIR, "security_threshold.png")
    fig.savefig(path)
    plt.close(fig)
    print(f"      [OK] {path}")
