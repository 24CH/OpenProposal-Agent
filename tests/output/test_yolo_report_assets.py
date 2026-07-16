import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import pandas as pd

from output.yolo_report_assets import (
    build_report_analysis,
    build_report_analysis_formal,
    generate_results_plot,
    load_results_csv,
)


def test_load_results_csv_exposes_expected_columns():
    csv_path = Path("E:/自然语言处理/results_better.csv")

    df = load_results_csv(csv_path)

    assert not df.empty
    assert "metrics/mAP_0.5" in df.columns
    assert "metrics/mAP_0.5:0.95" in df.columns
    assert df["epoch"].iloc[0] == 0


def test_generate_results_plot_writes_image(tmp_path):
    df = pd.DataFrame(
        {
            "epoch": [0, 1, 2],
            "train/box_loss": [0.08, 0.06, 0.05],
            "train/obj_loss": [0.03, 0.02, 0.015],
            "train/cls_loss": [0.05, 0.03, 0.02],
            "metrics/precision": [0.3, 0.5, 0.6],
            "metrics/recall": [0.2, 0.4, 0.5],
            "val/box_loss": [0.07, 0.06, 0.05],
            "val/obj_loss": [0.025, 0.023, 0.022],
            "val/cls_loss": [0.045, 0.03, 0.025],
            "metrics/mAP_0.5": [0.15, 0.35, 0.5],
            "metrics/mAP_0.5:0.95": [0.07, 0.18, 0.3],
        }
    )
    output_path = tmp_path / "results.png"

    generate_results_plot(df, output_path)

    assert output_path.exists()
    assert output_path.stat().st_size > 0


def test_build_report_analysis_mentions_key_metrics():
    csv_path = Path("E:/自然语言处理/results_better.csv")
    df = load_results_csv(csv_path)

    analysis = build_report_analysis(df)

    assert "mAP@0.5" in analysis
    assert "Precision" in analysis
    assert "Recall" in analysis
    assert "150" in analysis


def test_build_report_analysis_formal_looks_like_report_prose():
    csv_path = Path("E:/自然语言处理/results_better.csv")
    df = load_results_csv(csv_path)

    analysis = build_report_analysis_formal(df)

    assert "实验结果分析" in analysis
    assert "mAP@0.5" in analysis
    assert "召回率" in analysis
    assert "优化" in analysis
