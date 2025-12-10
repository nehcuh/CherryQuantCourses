#!/usr/bin/env python3
"""
期货配置定期更新调度脚本

本脚本用于定期更新期货配置文件，可以通过以下方式使用：

1. 直接运行更新：
   uv run python scripts/schedule_update.py --update

2. 添加到crontab中定期执行（如每天早上8点）：
   0 8 * * * cd /path/to/CherryQuant && uv run python scripts/schedule_update.py --update >> /path/to/CherryQuant/logs/update.log 2>&1

3. 设置一次性定时任务：
   uv run python scripts/schedule_update.py --at "08:00"

4. 设置每日定时任务（特定时间）：
   uv run python scripts/schedule_update.py --daily "08:00"

5. 设置周期性任务（每隔N小时）：
   uv run python scripts/schedule_update.py --interval 24
"""

import os
import sys
import argparse
import subprocess
import schedule
import time
from datetime import datetime
from pathlib import Path

# 定义项目根目录
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOGS_DIR = os.path.join(PROJECT_ROOT, "logs")

# 确保日志目录存在
Path(LOGS_DIR).mkdir(parents=True, exist_ok=True)


def log_message(message):
    """记录日志消息到控制台和日志文件"""
    timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    formatted_message = f"[{timestamp}] {message}"
    print(formatted_message)

    # 同时写入到日志文件
    log_file = os.path.join(LOGS_DIR, "schedule_update.log")
    with open(log_file, "a", encoding="utf-8") as f:
        f.write(formatted_message + "\n")


def run_update():
    """执行期货配置更新"""
    log_message("开始执行期货配置更新...")

    # 执行更新脚本
    script_path = os.path.join(PROJECT_ROOT, "scripts", "update_futures_config.py")
    result = subprocess.run(
        ["uv", "run", "python", script_path],
        capture_output=True,
        text=True
    )

    if result.returncode == 0:
        log_message("期货配置更新成功")

        # 记录成功信息
        success_log = os.path.join(LOGS_DIR, "update_success.log")
        with open(success_log, "a", encoding="utf-8") as f:
            f.write(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] 更新成功\n")

        return True
    else:
        log_message(f"期货配置更新失败: {result.stderr}")

        # 记录失败信息
        error_log = os.path.join(LOGS_DIR, "update_error.log")
        with open(error_log, "a", encoding="utf-8") as f:
            f.write(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] 更新失败: {result.stderr}\n")

        return False


def setup_daily_update(time_str):
    """设置每日定时更新"""
    log_message(f"设置每日定时更新，时间: {time_str}")

    # 解析时间字符串
    try:
        hour, minute = time_str.split(':')
        hour = int(hour)
        minute = int(minute)

        if hour < 0 or hour > 23 or minute < 0 or minute > 59:
            raise ValueError("时间格式不正确")
    except (ValueError, AttributeError):
        log_message("错误: 时间格式应为 HH:MM (24小时制)")
        return

    # 设置定时任务
    schedule.every().day.at(f"{hour:02d}:{minute:02d}").do(run_update)

    log_message("定时任务已设置，正在运行中...")

    # 持续运行
    while True:
        schedule.run_pending()
        time.sleep(60)  # 每分钟检查一次


def setup_interval_update(hours):
    """设置间隔更新"""
    log_message(f"设置每 {hours} 小时更新一次")

    # 设置定时任务
    schedule.every(hours).hours.do(run_update)

    log_message("定时任务已设置，正在运行中...")

    # 立即执行一次更新
    run_update()

    # 持续运行
    while True:
        schedule.run_pending()
        time.sleep(60)  # 每分钟检查一次


def setup_one_time_update(time_str):
    """设置一次性定时更新"""
    log_message(f"设置一次性定时更新，时间: {time_str}")

    # 解析时间字符串
    try:
        hour, minute = time_str.split(':')
        hour = int(hour)
        minute = int(minute)

        if hour < 0 or hour > 23 or minute < 0 or minute > 59:
            raise ValueError("时间格式不正确")
    except (ValueError, AttributeError):
        log_message("错误: 时间格式应为 HH:MM (24小时制)")
        return

    # 计算目标时间
    now = datetime.now()
    target = now.replace(hour=hour, minute=minute, second=0, microsecond=0)

    # 如果目标时间已过，设置为明天
    if target <= now:
        target = target.replace(day=target.day + 1)

    # 计算等待秒数
    wait_seconds = (target - now).total_seconds()

    log_message(f"将在 {target.strftime('%Y-%m-%d %H:%M:%S')} 执行更新")

    # 等待到指定时间
    time.sleep(wait_seconds)

    # 执行更新
    run_update()


def generate_crontab_entry(time_str="08:00"):
    """生成crontab条目"""
    hour, minute = time_str.split(':')

    project_path = os.path.dirname(PROJECT_ROOT)
    script_path = os.path.join(PROJECT_ROOT, "scripts", "schedule_update.py")
    log_path = os.path.join(LOGS_DIR, "cron_update.log")

    crontab_line = f"{minute} {hour} * * * cd {project_path} && uv run python {script_path} --update >> {log_path} 2>&1"

    print("要设置每日定时更新，请将以下行添加到您的crontab中:")
    print("```")
    print(crontab_line)
    print("```")
    print("\n可以通过以下命令编辑crontab:")
    print("crontab -e")


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="期货配置定期更新调度脚本")

    # 命令行参数
    parser.add_argument("--update", action="store_true", help="立即执行一次更新")
    parser.add_argument("--daily", metavar="HH:MM", help="设置每日定时更新，格式为HH:MM")
    parser.add_argument("--interval", type=int, metavar="N", help="设置每N小时更新一次")
    parser.add_argument("--at", metavar="HH:MM", help="设置一次性定时更新，格式为HH:MM")
    parser.add_argument("--crontab", metavar="HH:MM", nargs="?", const="08:00", help="生成crontab条目")

    args = parser.parse_args()

    # 处理不同的命令
    if args.update:
        # 立即执行更新
        run_update()
    elif args.daily:
        # 设置每日定时更新
        setup_daily_update(args.daily)
    elif args.interval:
        # 设置间隔更新
        setup_interval_update(args.interval)
    elif args.at:
        # 设置一次性定时更新
        setup_one_time_update(args.at)
    elif args.crontab:
        # 生成crontab条目
        generate_crontab_entry(args.crontab)
    else:
        # 显示帮助信息
        parser.print_help()

        # 显示使用示例
        print("\n使用示例:")
        print("1. 立即执行更新:")
        print("   uv run python scripts/schedule_update.py --update")
        print("\n2. 设置每日8点更新:")
        print("   uv run python scripts/schedule_update.py --daily 08:00")
        print("\n3. 设置每24小时更新一次:")
        print("   uv run python scripts/schedule_update.py --interval 24")
        print("\n4. 设置一次性更新:")
        print("   uv run python scripts/schedule_update.py --at 08:00")
        print("\n5. 生成crontab条目:")
        print("   uv run python scripts/schedule_update.py --crontab 08:00")


if __name__ == "__main__":
    main()
