#! /usr/bin/env python
"""
Application Entry Point
项目主入口，负责初始化环境、加载配置、
启动应用以及处理程序退出。
"""

import sys

from .func import create_parser,split_pdf,merge_pdf,convert_format


def main() -> int:
    """程序主函数"""

    parser = create_parser()
    args = parser.parse_args()

    try:
        if args.split:
            split_pdf(args.input, args.output, args.page_count, args.src_type, args.dst_type)
        elif args.merge:
            merge_pdf(args.input, args.output, args.dst_type)
        elif args.convert:
            convert_format(args.input, args.output,  args.src_type, args.dst_type)
        else:
            print(f'输入 python -m {__package__} -h 查看帮助信息.')
    except Exception as e:
        print(f"\n错误: {e}", file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())