"""
微信自动发送朋友圈 - CLI 入口

用法:
    python main.py calibrate        校准设备
    python main.py read            读取并保存昨日朋友圈
    python main.py send [--date YYYY-MM-DD]  重发指定日期的朋友圈
    python main.py list            列出可用日期的朋友圈
    python main.py clean           清理超过7天的数据
"""

import sys
import json
import argparse
from pathlib import Path
from datetime import datetime, timedelta

from utils.logger import Logger, get_logger
from utils.config import Config
from services.moments import MomentsService
from services.scheduler import cleanup_all
from services.device_calibration import calibrate_device


def setup():
    """初始化配置和日志"""
    # 加载配置
    Config.load("config.json")

    # 配置日志
    Logger.configure(
        log_dir=Config.get("log_dir", "log"),
        max_files=Config.get("log_max_files", 10),
        max_size=Config.get("log_max_size", 2097152),
        retention_days=Config.get("retention_days", 7)
    )


def cmd_calibrate(args):
    """校准设备"""
    logger = get_logger(__name__)
    logger.info("执行命令: calibrate")

    try:
        data = calibrate_device(force=args.force)
        logger.info("校准完成")
        print("✓ 设备校准完成")
        print(f"  屏幕分辨率: {data.get('screen_width')}x{data.get('screen_height')}")
        print(f"  导航栏坐标: {data.get('nav_tabs')}")
        print(f"  朋友圈入口: {data.get('sns_entry')}")
        print(f"  发布按钮: {data.get('publish_btn')}")
        print(f"  校准时间: {data.get('timestamp')}")
    except Exception as e:
        logger.error(f"校准失败: {e}")
        print(f"✗ 校准失败: {e}")
        sys.exit(1)


def cmd_read(args):
    """读取并保存昨日朋友圈"""
    logger = get_logger(__name__)
    logger.info("执行命令: read")

    service = MomentsService()
    success = service.read_and_save_yesterday()

    if success:
        logger.info("读取并保存朋友圈完成")
        print("✓ 读取并保存朋友圈完成")
    else:
        logger.error("读取并保存朋友圈失败")
        print("✗ 读取并保存朋友圈失败")
        sys.exit(1)


def cmd_send(args):
    """重发指定日期的朋友圈"""
    logger = get_logger(__name__)
    logger.info(f"执行命令: send, 日期: {args.date}")

    service = MomentsService()

    # 确定日期
    if args.date:
        date = args.date
    else:
        date = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")

    # 查找可用任务
    task = service.find_available_task(date)

    if task is None:
        logger.warning(f"在 {date} 附近7天内未找到可用的朋友圈任务")
        print(f"⚠ 在 {date} 附近7天内未找到可用的朋友圈任务")
        sys.exit(1)

    # 发送
    success = service.send_moment(task)

    if success:
        logger.info(f"朋友圈重发成功: {task.task_id}")
        print(f"✓ 朋友圈重发成功 (日期: {task.date})")
    else:
        logger.error(f"朋友圈重发失败: {task.task_id}")
        print("✗ 朋友圈重发失败")
        sys.exit(1)


def cmd_publish(args):
    """发布指定任务ID的朋友圈"""
    logger = get_logger(__name__)
    logger.info(f"执行命令: publish, task_ids: {args.task_id}")

    from utils.adb import get_default_device
    from services.moments_publisher import publish_moment
    from models.moment import MomentTask, TaskStatus

    # 获取设备
    adb = get_default_device()
    if adb is None:
        logger.error("无法获取 ADB 设备")
        print("✗ 无法获取 ADB 设备，请检查设备连接")
        sys.exit(1)

    # 校准
    calibration = calibrate_device()

    success_count = 0
    fail_count = 0

    for task_id in args.task_id:
        # 读取任务 JSON 文件
        task_file = Path("data/moments") / f"{task_id[:10]}.json"
        if not task_file.exists():
            logger.warning(f"任务文件不存在: {task_file}")
            print(f"⚠ 任务文件不存在: {task_id}")
            fail_count += 1
            continue

        try:
            with open(task_file, 'r', encoding='utf-8') as f:
                data = json.load(f)

            # 查找对应的任务
            task_data = None
            for t in data.get('tasks', []):
                if t.get('task_id') == task_id:
                    task_data = t
                    break

            if task_data is None:
                logger.warning(f"在文件中未找到任务: {task_id}")
                print(f"⚠ 在文件中未找到任务: {task_id}")
                fail_count += 1
                continue

            # 创建任务对象
            from models.moment import MomentTask as NewMomentTask
            task = NewMomentTask.from_dict(task_data)

            # 发布
            ok = publish_moment(adb, calibration, task)

            if ok:
                logger.info(f"发布成功: {task_id}")
                print(f"✓ 发布成功: {task_id}")
                success_count += 1
            else:
                logger.error(f"发布失败: {task_id}")
                print(f"✗ 发布失败: {task_id}")
                fail_count += 1

        except Exception as e:
            logger.error(f"发布任务 {task_id} 出错: {e}")
            print(f"✗ 发布任务 {task_id} 出错: {e}")
            fail_count += 1

    # 汇总
    logger.info(f"发布完成: 成功 {success_count}, 失败 {fail_count}")
    print(f"\n发布完成: 成功 {success_count}, 失败 {fail_count}")

    if fail_count > 0:
        sys.exit(1)


def cmd_list(args):
    """列出可用日期的朋友圈"""
    logger = get_logger(__name__)
    logger.info("执行命令: list")

    service = MomentsService()
    dates = service.list_available_dates()

    if not dates:
        print("没有可用的朋友圈记录")
        return

    print("可用日期:")
    for item in dates:
        print(f"  - {item['date']} ({item['task_count']} 条任务)")


def cmd_clean(args):
    """清理超过7天的数据"""
    logger = get_logger(__name__)
    logger.info("执行命令: clean")

    retention_days = Config.get("retention_days", 7)
    stats = cleanup_all(retention_days=retention_days)

    print(f"✓ 清理完成")
    print(f"  - 删除数据文件: {stats['data_files']} 个")
    print(f"  - 删除日志文件: {stats['log_files']} 个")


def main():
    """主入口"""
    parser = argparse.ArgumentParser(
        description="微信自动发送朋友圈",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python main.py calibrate        校准设备
  python main.py calibrate --force 强制重新校准
  python main.py read             读取并保存昨日朋友圈
  python main.py publish --task-id 2026-05-01-001  发布指定任务ID的朋友圈
  python main.py send            重发昨日的朋友圈
  python main.py send --date 2026-04-30  重发指定日期的朋友圈
  python main.py list            列出可用日期的朋友圈
  python main.py clean           清理超过7天的数据
        """
    )

    subparsers = parser.add_subparsers(dest="command", help="子命令")

    # calibrate 命令
    calibrate_parser = subparsers.add_parser("calibrate", help="校准设备")
    calibrate_parser.add_argument(
        "--force",
        action="store_true",
        help="强制重新校准"
    )

    # read 命令
    subparsers.add_parser("read", help="读取并保存昨日朋友圈")

    # publish 命令
    publish_parser = subparsers.add_parser("publish", help="发布指定任务ID的朋友圈")
    publish_parser.add_argument(
        "--task-id",
        type=str,
        nargs='+',
        required=True,
        help="任务ID列表"
    )

    # send 命令
    send_parser = subparsers.add_parser("send", help="重发指定日期的朋友圈")
    send_parser.add_argument(
        "--date",
        type=str,
        help="指定日期 (格式: YYYY-MM-DD，默认为昨天)"
    )

    # list 命令
    subparsers.add_parser("list", help="列出可用日期的朋友圈")

    # clean 命令
    subparsers.add_parser("clean", help="清理超过7天的数据")

    args = parser.parse_args()

    # 没有子命令时显示帮助
    if args.command is None:
        parser.print_help()
        sys.exit(1)

    # 初始化
    try:
        setup()
    except Exception as e:
        print(f"初始化失败: {e}")
        sys.exit(1)

    # 执行子命令
    if args.command == "calibrate":
        cmd_calibrate(args)
    elif args.command == "read":
        cmd_read(args)
    elif args.command == "publish":
        cmd_publish(args)
    elif args.command == "send":
        cmd_send(args)
    elif args.command == "list":
        cmd_list(args)
    elif args.command == "clean":
        cmd_clean(args)


if __name__ == "__main__":
    main()
