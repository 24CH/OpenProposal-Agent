"""CLI 入口 — 本科毕业论文开题报告智能审核系统"""

import argparse
import sys
import os
from pathlib import Path

# 确保项目根在 Python path 中
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from proposal_review_agent.graph.workflow import run_review
from proposal_review_agent.rag.knowledge_base import KnowledgeBaseBuilder


def cmd_build_kb(args):
    """构建 RAG 知识库"""
    data_dir = args.data_dir or os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "rag", "data"
    )
    print(f"正在从 {data_dir} 构建知识库...")
    builder = KnowledgeBaseBuilder()
    count = builder.build(data_dir)
    print(f"知识库构建完成！共 {count} 条知识片段。")


def cmd_review(args):
    """审核开题报告"""
    file_path = args.file
    if not os.path.exists(file_path):
        print(f"错误：文件不存在 - {file_path}")
        sys.exit(1)

    result = run_review(file_path)

    if "error" in result:
        print(f"\n审核出错: {result['error']}")
        sys.exit(1)

    # 输出审核报告
    output_dir = args.output or os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "output"
    )
    os.makedirs(output_dir, exist_ok=True)

    # 保存 Markdown 报告
    md_path = os.path.join(output_dir, "审核报告.md")
    with open(md_path, "w", encoding="utf-8") as f:
        f.write(result["report"])
    print(f"\nMarkdown 报告已保存至: {md_path}")

    # 保存 JSON 结果
    json_path = os.path.join(output_dir, "审核结果.json")
    import json
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(result["json_output"], f, ensure_ascii=False, indent=2)
    print(f"JSON 结果已保存至: {json_path}")

    # 打印报告摘要
    print("\n" + result["report"])


def main():
    parser = argparse.ArgumentParser(
        description="本科毕业论文开题报告智能审核系统 (OpenProposal-Agent)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # 构建知识库
  python -m proposal_review_agent.main build-kb

  # 审核开题报告
  python -m proposal_review_agent.main review "开题报告.docx"
  python -m proposal_review_agent.main review "开题报告.pdf" -o ./output
        """
    )

    subparsers = parser.add_subparsers(dest="command", help="可用命令")

    # build-kb 命令
    build_parser = subparsers.add_parser("build-kb", help="构建 RAG 知识库")
    build_parser.add_argument("--data-dir", help="知识库数据目录路径")
    build_parser.set_defaults(func=cmd_build_kb)

    # review 命令
    review_parser = subparsers.add_parser("review", help="审核开题报告")
    review_parser.add_argument("file", help="开题报告文件路径 (DOCX/PDF)")
    review_parser.add_argument("-o", "--output", help="输出目录路径")
    review_parser.set_defaults(func=cmd_review)

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(1)

    args.func(args)


if __name__ == "__main__":
    main()
