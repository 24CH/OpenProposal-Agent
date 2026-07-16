from pathlib import Path

from output.yolo_report_assets import (
    generate_results_plot,
    load_results_csv,
    write_report_analysis,
    write_report_analysis_formal,
)


def main() -> None:
    csv_path = Path("E:/自然语言处理/results_better.csv")
    output_dir = Path("E:/自然语言处理/output/yolo_report")
    df = load_results_csv(csv_path)
    generate_results_plot(df, output_dir / "results.png")
    write_report_analysis(df, output_dir / "report_analysis.txt")
    write_report_analysis_formal(df, output_dir / "report_analysis_formal.txt")


if __name__ == "__main__":
    main()
