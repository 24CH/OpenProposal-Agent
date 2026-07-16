"""快速测试脚本 — 用张三的开题报告运行完整审核流程"""

import sys
import os

# 确保项目路径在 sys.path 中
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from proposal_review_agent.graph.workflow import run_review

# 测试文件路径
TEST_FILE = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "本科毕业论文（设计）开题报告_张三_v1.docx"
)


def main():
    print("=" * 60)
    print(" OpenProposal-Agent 测试运行")
    print("=" * 60)
    print(f"\n测试文件: {TEST_FILE}")
    print(f"文件存在: {os.path.exists(TEST_FILE)}")

    if not os.path.exists(TEST_FILE):
        # 尝试 PDF 版本
        pdf_file = TEST_FILE.replace('.docx', '.pdf')
        print(f"尝试 PDF: {pdf_file}")
        print(f"PDF存在: {os.path.exists(pdf_file)}")
        if os.path.exists(pdf_file):
            run_test(pdf_file)
        else:
            print("测试文件未找到！请检查文件路径。")
    else:
        run_test(TEST_FILE)


def run_test(file_path):
    print("\n启动审核流程...\n")
    result = run_review(file_path)

    if "error" in result:
        print(f"\n 审核出错: {result['error']}")
        return

    # 保存报告
    output_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")
    os.makedirs(output_dir, exist_ok=True)

    md_path = os.path.join(output_dir, "审核报告_张三_v1.md")
    with open(md_path, "w", encoding="utf-8") as f:
        f.write(result["report"])

    import json
    json_path = os.path.join(output_dir, "审核结果_张三_v1.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(result["json_output"], f, ensure_ascii=False, indent=2)

    print(f"\n 报告已保存:")
    print(f"  Markdown: {md_path}")
    print(f"  JSON: {json_path}")


if __name__ == "__main__":
    main()
