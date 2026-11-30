# -*- coding: utf-8 -*-
"""
生成三张核心图（数据源：data/rfm_segments_summary.csv）

用法：
    python scripts/make_figures.py
输出：
    figures/01_pareto_gmv.png          谁在贡献业绩（帕累托）
    figures/02_gap_people_vs_money.png  人数与金额倒挂
    figures/03_recall_priority.png      召回优先级 P0–P3
"""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.font_manager as fm
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import Patch

# ---------------------------------------------------------------- 中文字体
# Windows 用微软雅黑，Linux / macOS 回退到 Noto Sans CJK / 苹方，避免图上出现方框
for _fp in [r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\msyhbd.ttc",
            "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
            "/System/Library/Fonts/PingFang.ttc"]:
    if os.path.exists(_fp):
        try:
            fm.fontManager.addfont(_fp)
        except Exception:
            pass
plt.rcParams["font.family"] = "sans-serif"
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "Noto Sans CJK SC",
                                   "PingFang SC", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data", "rfm_segments_summary.csv")
OUT = os.path.join(ROOT, "figures")
os.makedirs(OUT, exist_ok=True)

C_HI, C_MID, C_LO = "#C0392B", "#E8A33D", "#5D6D7E"
C_LINE, GRID = "#2C3E50", "#E5E8EB"
LAYER_COLOR = [C_HI, "#E67E22", "#E8A33D", C_LO]

NAME = {
    "333": "333 近期·高频·高额", "313": "313 近期·低频·高额", "133": "133 沉睡·高频·高额",
    "113": "113 沉睡·低频·高额", "233": "233 中活·高频·高额", "213": "213 中活·低频·高额",
    "123": "123 沉睡·中频·高额", "212": "212 中活·低频·中额", "312": "312 近期·低频·中额",
    "112": "112 沉睡·低频·中额", "211": "211 中活·低频·低额", "311": "311 近期·低频·低额",
    "111": "111 沉睡·低频·低额", "221": "221 中活·中频·低额", "121": "121 沉睡·中频·低额",
    "322": "322 近期·中频·中额", "222": "222 中活·中频·中额", "122": "122 沉睡·中频·中额",
    "331": "331 近期·高频·低额", "131": "131 沉睡·高频·低额", "321": "321 近期·中频·低额",
    "231": "231 中活·高频·低额", "223": "223 中活·中频·高额", "232": "232 中活·高频·中额",
    "332": "332 近期·高频·中额",
}


def load():
    df = pd.read_csv(DATA, encoding="utf-8-sig", dtype={"rfm_group": str})
    df["rfm_group"] = df["rfm_group"].str.zfill(3)
    df = df.sort_values("gmv", ascending=False).reset_index(drop=True)
    n, tot = df["users"].sum(), df["gmv"].sum()
    df["user_pct"] = df["users"] / n * 100
    df["gmv_pct"] = df["gmv"] / tot * 100
    return df, n, tot


def mcolor(code):
    return C_HI if code[2] == "3" else (C_MID if code[2] == "2" else C_LO)


def style(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.spines["left"].set_color(GRID)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(colors="#7F8C8D", labelsize=9)
    ax.set_axisbelow(True)


def fig_pareto(t, n, tot):
    fig, ax = plt.subplots(figsize=(11, 6.2), dpi=150)
    x = np.arange(len(t))
    ax.bar(x, t.gmv_pct.values, color=[mcolor(c) for c in t.rfm_group], width=0.72, zorder=3)
    ax.set_ylabel("消费金额占比（%）", fontsize=11, color=C_LINE)
    ax.set_xlabel("RFM 组合（3 位编码 = R+F+M，3 高 / 2 中 / 1 低）", fontsize=10.5,
                  color=C_LINE, labelpad=8)
    ax.set_ylim(0, 36)
    ax.grid(axis="y", color=GRID, linewidth=1, zorder=0)
    style(ax)

    top_n = 8
    ax.set_xticks(x)
    ax.set_xticklabels([c if i < top_n else "" for i, c in enumerate(t.rfm_group)],
                       fontsize=11, fontweight="bold", color=C_LINE)
    for i in range(top_n):
        v = t.gmv_pct.values[i]
        if i < 4:
            ax.text(i, v / 2, f"{v:.1f}%", ha="center", va="center", fontsize=10,
                    fontweight="bold", color="white", zorder=6, rotation=90,
                    bbox=dict(facecolor=C_HI, edgecolor="none", pad=0.8))
        else:
            ax.text(i, v + 0.7, f"{v:.1f}%", ha="center", va="bottom", fontsize=9.5,
                    fontweight="bold", color=C_LINE, zorder=6)

    ax2 = ax.twinx()
    # 关键：twinx 的 ax2 整体绘制在 ax 之上，必须把 ax 抬到更上层（并透明化背景），
    # 否则累计线会压在柱内文字上，无论 artist 的 zorder 怎么设。
    ax2.set_zorder(1)
    ax.set_zorder(2)
    ax.patch.set_visible(False)

    cum = t.gmv_pct.cumsum().values
    ax2.plot(x, cum, color="#8494A3", linewidth=1.6, marker="o", markersize=3.6, zorder=5,
             markerfacecolor="white", markeredgewidth=1.2)
    ax2.set_ylim(0, 105)
    ax2.set_ylabel("累计贡献（%）", fontsize=11, color=C_LINE)
    ax2.tick_params(colors="#7F8C8D", labelsize=9)
    for s in ("top", "left"):
        ax2.spines[s].set_visible(False)
    ax2.spines["right"].set_color(GRID)
    ax2.axhline(80, color="#B3B8BD", linestyle=":", linewidth=1.2, zorder=2)
    ax2.text(len(t) - 0.4, 81.5, "80% 线", ha="right", fontsize=9, color="#7F8C8D")

    k80 = int(np.searchsorted(cum, 80) + 1)
    ax2.annotate(f"累计到第 {k80} 类即达 {cum[k80 - 1]:.0f}%\n"
                 f"前 3 类已占 {cum[2]:.0f}%，却只用 {t.user_pct.values[:3].sum():.1f}% 的人",
                 xy=(k80 - 1, cum[k80 - 1]), xytext=(k80 + 1.0, 42),
                 fontsize=10.5, color=C_HI, fontweight="bold", linespacing=1.5,
                 arrowprops=dict(arrowstyle="->", color=C_HI, lw=1.4,
                                 connectionstyle="arc3,rad=-0.2"))

    ax.legend(handles=[Patch(color=C_HI, label="M 高档（单次花大钱）"),
                       Patch(color=C_MID, label="M 中档"),
                       Patch(color=C_LO, label="M 低档（长尾）")],
              loc="upper right", frameon=False, fontsize=9.5, bbox_to_anchor=(1.0, 0.78))

    fig.text(0.008, 0.975, "谁在贡献业绩：25 类人群中前三类拿走六成金额",
             fontsize=15.5, fontweight="bold", color=C_LINE, va="top")
    fig.text(0.008, 0.918, f"样本 {n:,} 人次·年度   总消费 {tot / 1e8:.2f} 亿元   "
                           "柱=金额占比   折线=累计占比",
             fontsize=9.5, color="#7F8C8D", va="top")
    fig.subplots_adjust(top=0.855, left=0.075, right=0.93, bottom=0.115)
    fig.savefig(os.path.join(OUT, "01_pareto_gmv.png"), facecolor="white")
    plt.close(fig)


def fig_gap(t):
    sel = t.head(9)
    fig, ax = plt.subplots(figsize=(10.5, 6.0), dpi=150)
    y = np.arange(len(sel))[::-1]
    ax.barh(y + 0.235, sel.user_pct.values, height=0.30, color="#AEB6BF", zorder=3,
            label="人数占比")
    ax.barh(y - 0.235, sel.gmv_pct.values, height=0.30,
            color=[mcolor(c) for c in sel.rfm_group], zorder=3, label="金额占比")
    ax.set_yticks(y)
    ax.set_yticklabels([NAME.get(c, c) for c in sel.rfm_group], fontsize=9.5, color=C_LINE)
    ax.set_xlabel("占比（%）", fontsize=11, color=C_LINE)
    ax.set_xlim(0, 36)
    ax.grid(axis="x", color=GRID, linewidth=1, zorder=0)
    style(ax)

    for i, yy in enumerate(y):
        a, b = sel.user_pct.values[i], sel.gmv_pct.values[i]
        ratio = b / a if a > 0 else 0
        ax.text(max(a, b) + 0.7, yy, f"×{ratio:.1f}", va="center", ha="left",
                fontsize=9.5, fontweight="bold",
                color=C_HI if ratio >= 2 else ("#7F8C8D" if ratio >= 0.8 else C_LO))
        if a >= 3:
            ax.text(a / 2, yy + 0.235, f"{a:.1f}%", va="center", ha="center",
                    fontsize=8.5, color="#4D5656", fontweight="bold")
        else:
            ax.text(a + 0.4, yy + 0.235, f"{a:.1f}%", va="center", ha="left",
                    fontsize=8.5, color="#4D5656", fontweight="bold")
        ax.text(b / 2, yy - 0.235, f"{b:.1f}%", va="center", ha="center",
                fontsize=8.5, color="white", fontweight="bold")

    ax.legend(loc="lower right", frameon=False, fontsize=9.5, bbox_to_anchor=(1.0, 0.02))
    fig.text(0.008, 0.975, "人数与金额严重倒挂：少数人撑起大盘",
             fontsize=15.5, fontweight="bold", color=C_LINE, va="top")
    fig.text(0.008, 0.918, "右侧 ×N = 金额占比 ÷ 人数占比；×13 表示「用 1/13 的人力占比做出同等金额贡献」，"
                           "×0.2 表示效率只有平均的 1/5",
             fontsize=9.5, color="#7F8C8D", va="top")
    fig.subplots_adjust(top=0.855, left=0.185, right=0.95, bottom=0.13)
    fig.savefig(os.path.join(OUT, "02_gap_people_vs_money.png"), facecolor="white")
    plt.close(fig)


def fig_priority(t, n, tot):
    layers = [("P0  流失大客户", ["233", "133"], "1v1 人工挽回"),
              ("P1  高额待复购", ["213", "313"], "30 天复购券"),
              ("P2  高额已沉睡", ["113", "123"], "大额唤回"),
              ("P3  大众与长尾", None, "自动化触达")]
    rows = []
    for name, codes, act in layers:
        if codes is None:  # P3 = 扣除 P0–P2 之后的全部剩余
            d = t[~t.rfm_group.isin(["233", "133", "213", "313", "113", "123"])]
        else:
            d = t[t.rfm_group.isin(codes)]
        rows.append((name, act, len(d), d.users.sum() / n * 100, d.gmv.sum() / tot * 100,
                     d.gmv.sum() / d.users.sum()))
    lay = pd.DataFrame(rows, columns=["层", "动作", "类数", "人次占比", "金额占比", "人均"])

    fig = plt.figure(figsize=(11.2, 5.6), dpi=150)
    gs = fig.add_gridspec(1, 2, width_ratios=[1.08, 1], wspace=0.22)

    ax = fig.add_subplot(gs[0, 0])
    yy = np.arange(len(lay))[::-1]
    ax.barh(yy + 0.19, lay.人次占比, height=0.32, color="#AEB6BF", zorder=3)
    ax.barh(yy - 0.19, lay.金额占比, height=0.32, color=LAYER_COLOR, zorder=3)
    ax.set_yticks(yy)
    ax.set_yticklabels(lay.层, fontsize=10.5, fontweight="bold", color=C_LINE)
    ax.set_ylim(-0.5, 3.5)
    ax.set_xlim(0, 82)
    ax.set_xlabel("占比（%）", fontsize=10.5, color=C_LINE, labelpad=6)
    ax.grid(axis="x", color=GRID, linewidth=1, zorder=0)
    style(ax)
    for i, y0 in enumerate(yy):
        b, a = lay.金额占比.values[i], lay.人次占比.values[i]
        ax.text(b + 1.2, y0 - 0.19, f"{b:.1f}%", va="center", fontsize=9,
                fontweight="bold", color=C_LINE)
        if a > 60:
            ax.text(a - 1.5, y0 + 0.19, f"{a:.1f}%", va="center", ha="right", fontsize=9,
                    fontweight="bold", color="white")
        else:
            ax.text(a + 1.2, y0 + 0.19, f"{a:.1f}%", va="center", fontsize=9, color="#7F8C8D")
    ax.set_title("人数占比（灰） vs 金额占比（彩）", fontsize=12, fontweight="bold",
                 color=C_LINE, loc="left", pad=12)

    ax = fig.add_subplot(gs[0, 1])
    ax.axis("off")
    ax.set_xlim(0, 1)
    ax.set_ylim(-0.5, 3.5)
    for i, r in enumerate(lay.itertuples()):
        y0 = len(lay) - 1 - i
        ax.add_patch(plt.Rectangle((0.02, y0 - 0.34), 0.96, 0.68, facecolor="#F6F8F9",
                                   edgecolor=GRID, linewidth=1, zorder=1))
        ax.add_patch(plt.Rectangle((0.02, y0 - 0.34), 0.032, 0.68,
                                   facecolor=LAYER_COLOR[i], edgecolor="none", zorder=2))
        ax.text(0.085, y0 + 0.13, r.层, fontsize=10.5, fontweight="bold",
                color=C_LINE, va="center")
        ax.text(0.085, y0 - 0.15, f"{r.动作}   人均 {r.人均:,.0f} 元",
                fontsize=9, color="#5D6D7E", va="center")
    ax.set_title("对应运营动作", fontsize=12, fontweight="bold", color=C_LINE, loc="left", pad=12)

    fig.text(0.008, 0.968, "召回优先级：先救「人少钱多」，再放手长尾",
             fontsize=15.5, fontweight="bold", color=C_LINE, va="top")
    fig.text(0.008, 0.905, "排序依据 = 金额流失风险 × 可召回性；"
                           f"P0 仅 {lay.人次占比.values[0]:.1f}% 的人却握着 "
                           f"{lay.金额占比.values[0]:.1f}% 的金额",
             fontsize=9.5, color="#7F8C8D", va="top")
    fig.subplots_adjust(top=0.80, left=0.105, right=0.985, bottom=0.115)
    fig.savefig(os.path.join(OUT, "03_recall_priority.png"), facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    t, n, tot = load()
    fig_pareto(t, n, tot)
    fig_gap(t)
    fig_priority(t, n, tot)
    print(f"已生成 3 张图 -> {OUT}")
