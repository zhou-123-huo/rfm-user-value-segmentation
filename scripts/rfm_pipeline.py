# -*- coding: utf-8 -*-
"""
电商用户价值 RFM 分群分析 —— 端到端计算脚本

输入：sales.xlsx（4 个年度订单 sheet + 会员等级 sheet）
输出：sale_rfm_group.xlsx（会员 × 年度 的 R / F / M 原始值与三分法评分）

用法：
    python scripts/rfm_pipeline.py --input data/sales.xlsx --output data/sale_rfm_group.xlsx

说明：
    原始数据集不在本仓库中（含真实订单，见 README「数据来源」）。
    若只想复现图表，无需本脚本 —— 直接用 data/rfm_segments_summary.csv 跑 make_figures.py。
"""
import argparse
import os

import pandas as pd

# ---------------------------------------------------------------- 分箱边界
# 三分法（低 / 中 / 高）。边界来自对当年分布的观察，换数据集必须重新校准，
# 否则会出现某一档几乎无人落入、该维度失去区分度的问题（详见 README 第 6 节）。
R_BINS = [-1, 79, 255, 365]      # R：距年末天数，越小越好 -> 3 / 2 / 1
F_BINS = [0, 2, 5, 130]          # F：年订单笔数，越多越好   -> 1 / 2 / 3
M_BINS = [1, 69, 1199, 206252]   # M：年消费金额，越多越好   -> 1 / 2 / 3

SHEET_NAMES = ["2015", "2016", "2017", "2018", "会员等级"]


def load(path: str) -> dict:
    """一次读多表，返回 {sheet 名: DataFrame}。"""
    return pd.read_excel(path, sheet_name=SHEET_NAMES)


def clean(sheet_dict: dict) -> pd.DataFrame:
    """清洗 4 张年度表并纵向合并，同时构造 R 所需的统一基准日。"""
    frames = []
    for name in SHEET_NAMES[:-1]:
        df = sheet_dict[name]
        df = df.dropna()                                  # 剔除缺失记录
        df = df[df["订单金额"] > 1]                        # 剔除 1 元以下的异常订单
        # 关键一步：把「当年最后一个交易日」固化成列，作为全表统一的 R 基准日。
        # 若直接用 today()，历史年份的 R 会随运行日期漂移，结果不可复现。
        df = df.assign(max_year_date=df["提交日期"].max())
        frames.append(df)

    df = pd.concat(frames, ignore_index=True)
    df["year"] = df["提交日期"].dt.year
    df["date_interval"] = (df["max_year_date"] - df["提交日期"]).dt.days
    return df


def build_rfm(df: pd.DataFrame) -> pd.DataFrame:
    """按「年度 + 会员」聚合出 R / F / M 三项原始值。"""
    rfm = df.groupby(["year", "会员ID"], as_index=False).agg(
        date_interval=("date_interval", "min"),   # R：最近一次购买
        订单号=("订单号", "count"),                # F：购买笔数
        订单金额=("订单金额", "sum"),               # M：累计金额
    )
    rfm.columns = ["year", "会员ID", "r", "f", "m"]
    return rfm


def score(rfm: pd.DataFrame) -> pd.DataFrame:
    """三分法打分并拼接成 rfm_group（如 '313'）。"""
    rfm = rfm.copy()
    # R 越小越好，所以标签要倒序给（3 / 2 / 1），这是本案例最容易写错的一行
    rfm["r_label"] = pd.cut(rfm["r"], bins=R_BINS, labels=[3, 2, 1]).astype(str)
    rfm["f_label"] = pd.cut(rfm["f"], bins=F_BINS, labels=[1, 2, 3]).astype(str)
    rfm["m_label"] = pd.cut(rfm["m"], bins=M_BINS, labels=[1, 2, 3]).astype(str)
    rfm["rfm_group"] = rfm["r_label"] + rfm["f_label"] + rfm["m_label"]
    return rfm


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default="data/sales.xlsx")
    ap.add_argument("--output", default="data/sale_rfm_group.xlsx")
    args = ap.parse_args()

    if not os.path.exists(args.input):
        raise SystemExit(
            f"未找到 {args.input}。原始数据不在仓库内，请先按 README「数据来源」获取；"
            "若只需复现图表，直接运行 scripts/make_figures.py。"
        )

    sheet_dict = load(args.input)
    df = clean(sheet_dict)
    rfm = build_rfm(df)
    rfm = score(rfm)

    os.makedirs(os.path.dirname(args.output) or ".", exist_ok=True)
    rfm.to_excel(args.output, index=False)

    print(f"订单记录 {len(df):,} 条 -> 会员×年度 {len(rfm):,} 条 -> 组合 {rfm.rfm_group.nunique()} 类")
    print(rfm.rfm_group.value_counts().head(8).to_string())
    print(f"已写出 {args.output}")


if __name__ == "__main__":
    main()
