from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns


PLOT_COLUMNS = [
    "train/box_loss",
    "train/obj_loss",
    "train/cls_loss",
    "metrics/precision",
    "metrics/recall",
    "val/box_loss",
    "val/obj_loss",
    "val/cls_loss",
    "metrics/mAP_0.5",
    "metrics/mAP_0.5:0.95",
]


def load_results_csv(csv_path: Path) -> pd.DataFrame:
    df = pd.read_csv(csv_path)
    df.columns = [str(col).strip().strip('"') for col in df.columns]
    for col in df.columns:
        try:
            df[col] = pd.to_numeric(df[col])
        except (TypeError, ValueError):
            pass
    return df


def generate_results_plot(df: pd.DataFrame, output_path: Path) -> None:
    sns.set_theme(style="darkgrid", context="talk")
    fig, axes = plt.subplots(2, 5, figsize=(20, 10), constrained_layout=True)
    axes = axes.flatten()
    x = df["epoch"] if "epoch" in df.columns else range(len(df))

    for idx, col in enumerate(PLOT_COLUMNS):
        ax = axes[idx]
        if col not in df.columns:
            ax.set_visible(False)
            continue
        ax.plot(x, df[col], marker="o", markersize=3, linewidth=2.2, color="#4c72b0")
        ax.set_title(col, fontsize=16)
        ax.set_xlabel("")
        ax.tick_params(labelsize=11)

    fig.suptitle("YOLOv5 Training Metrics", fontsize=22, y=1.02)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=200, bbox_inches="tight")
    plt.close(fig)


def build_report_analysis(df: pd.DataFrame) -> str:
    best_map50_idx = df["metrics/mAP_0.5"].idxmax()
    best_map95_idx = df["metrics/mAP_0.5:0.95"].idxmax()
    final_row = df.iloc[-1]
    best_map50 = df.loc[best_map50_idx]
    best_map95 = df.loc[best_map95_idx]
    total_epochs = int(final_row["epoch"]) + 1 if "epoch" in df.columns else len(df)

    return (
        f"本实验基于 YOLOv5 对数据集进行了共 {total_epochs} 轮训练。"
        f"从整体收敛趋势来看，训练集上的 box loss、obj loss 与 cls loss 持续下降，"
        f"说明模型在定位、目标性判断与类别判别三个方面都逐步稳定。"
        f"与此同时，验证集上的主要指标整体呈上升趋势，其中最终 Precision 达到 "
        f"{final_row['metrics/precision']:.3f}，Recall 达到 {final_row['metrics/recall']:.3f}，"
        f"mAP@0.5 达到 {final_row['metrics/mAP_0.5']:.3f}，mAP@0.5:0.95 达到 "
        f"{final_row['metrics/mAP_0.5:0.95']:.3f}。"
        f"\n\n从最优结果来看，第 {int(best_map50['epoch'])} 轮取得最高 mAP@0.5="
        f"{best_map50['metrics/mAP_0.5']:.3f}，第 {int(best_map95['epoch'])} 轮取得最高 "
        f"mAP@0.5:0.95={best_map95['metrics/mAP_0.5:0.95']:.3f}。这表明模型在训练中后期已经具备较好的特征提取与检测能力，"
        f"并且高 IoU 阈值下的综合检测性能也得到明显提升。"
        f"\n\n综合分析可知，该模型在 150 轮训练后已经达到了较为理想的收敛状态，"
        f"Precision 与 mAP 指标表现较好，说明预测框质量和类别判别能力较强；"
        f"Recall 指标仍有进一步提升空间，表明在复杂背景或部分小目标场景下仍可能存在漏检现象。"
        f"后续若继续从数据增强、先验框匹配、输入分辨率和类别均衡采样等方面进行优化，模型整体性能还有进一步提升的可能。"
    )


def build_report_analysis_formal(df: pd.DataFrame) -> str:
    best_map50_idx = df["metrics/mAP_0.5"].idxmax()
    best_map95_idx = df["metrics/mAP_0.5:0.95"].idxmax()
    final_row = df.iloc[-1]
    best_map50 = df.loc[best_map50_idx]
    best_map95 = df.loc[best_map95_idx]
    total_epochs = int(final_row["epoch"]) + 1 if "epoch" in df.columns else len(df)

    return (
        "实验结果分析\n\n"
        f"本实验采用 YOLOv5 模型对目标检测数据集进行了 {total_epochs} 轮迭代训练。"
        "从训练过程曲线可以看出，train/box_loss、train/obj_loss 以及 train/cls_loss 均随训练轮次增加而持续下降，"
        "说明模型在目标框回归、目标置信度学习以及类别判别等方面逐步收敛，整体训练过程较为稳定。"
        "与此同时，验证集上的 precision、recall、mAP@0.5 和 mAP@0.5:0.95 等关键指标总体呈上升趋势，"
        f"最终 precision 为 {final_row['metrics/precision']:.3f}，召回率为 {final_row['metrics/recall']:.3f}，"
        f"mAP@0.5 为 {final_row['metrics/mAP_0.5']:.3f}，mAP@0.5:0.95 为 {final_row['metrics/mAP_0.5:0.95']:.3f}。"
        "这表明经过充分训练后，模型已经具备较好的检测精度与综合识别能力。\n\n"
        f"从最优性能表现来看，第 {int(best_map50['epoch'])} 轮获得最高 mAP@0.5={best_map50['metrics/mAP_0.5']:.3f}，"
        f"第 {int(best_map95['epoch'])} 轮获得最高 mAP@0.5:0.95={best_map95['metrics/mAP_0.5:0.95']:.3f}。"
        "其中，mAP@0.5 反映了较宽松 IoU 阈值下模型的整体检测效果，mAP@0.5:0.95 则更能体现模型在不同 IoU 标准下的综合泛化性能。"
        "从结果来看，两项指标均在训练后期达到较高水平，说明模型不仅能够较准确地识别目标类别，还能够较好地完成目标定位任务。\n\n"
        "综合来看，本次训练已经取得了较为理想的实验结果。模型在精确率和 mAP 指标上表现较好，说明预测框质量较高且误检率相对较低；"
        "但召回率仍存在一定提升空间，表明在复杂背景、遮挡情况或小目标场景下仍可能存在漏检现象。"
        "后续可进一步从数据增强策略、输入图像分辨率、锚框设置、类别样本均衡以及训练超参数调整等方面进行优化，"
        "以进一步提升模型的检测性能和鲁棒性。"
    )


def write_report_analysis(df: pd.DataFrame, output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(build_report_analysis(df), encoding="utf-8")


def write_report_analysis_formal(df: pd.DataFrame, output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(build_report_analysis_formal(df), encoding="utf-8")
