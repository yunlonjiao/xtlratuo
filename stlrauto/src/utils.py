import os
import yaml
import pygetwindow as gw
import random
import time
from loguru import logger

# 项目根目录
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def init_logger():
    """初始化日志配置"""
    logger.remove()
    # 输出到文件
    logger.add(
        os.path.join(ROOT_DIR, "auto_operation.log"),
        format="{time:YYYY-MM-DD HH:mm:ss} | {level} | {message}",
        level="INFO",
        rotation="10 MB"
    )
    # 输出到控制台
    logger.add(
        lambda msg: print(msg, end=""),
        format="{time:HH:mm:ss} | {level} | {message}",
        level="INFO"
    )
    return logger


def load_config(config_name="settings.yaml"):
    """加载配置文件"""
    try:
        config_path = os.path.join(ROOT_DIR, "config", config_name)
        with open(config_path, "r", encoding="utf-8") as f:
            return yaml.safe_load(f) or {}
    except FileNotFoundError:
        logger.error(f"配置文件不存在：{config_path}")
        raise
    except yaml.YAMLError as e:
        logger.error(f"配置文件解析错误：{str(e)}")
        raise


def get_app_window_region(app_title: str) -> tuple:
    """获取目标应用窗口区域"""
    try:
        windows = gw.getWindowsWithTitle(app_title)
        if not windows:
            logger.error(f"未找到标题包含 '{app_title}' 的窗口")
            return None

        window = windows[0]
        # 检查窗口可见性
        is_visible = False
        if hasattr(window, 'isVisible'):
            is_visible = window.isVisible
        elif hasattr(window, 'visible'):
            is_visible = window.visible
        else:
            is_visible = True

        if not is_visible:
            logger.error(f"窗口 '{app_title}' 不可见（请取消最小化）")
            return None

        region = (window.left, window.top, window.width, window.height)
        logger.info(f"获取窗口区域成功：{region}（标题：{window.title}）")
        return region
    except Exception as e:
        logger.error(f"获取窗口区域失败：{str(e)}")
        return None


def get_random_interval(min_val, max_val):
    """生成随机间隔"""
    if min_val > max_val:
        min_val, max_val = max_val, min_val
    return round(random.uniform(min_val, max_val), 2)


def click_target_and_enter(
    config, target_detector, controller, enter_detector,
    target_name, target_template, max_retry=3
):
    """
    严格按顺序执行：
    1. 检测目标（如waterwind）
    2. 点击目标
    3. 延迟后重新检测enter（基于最新界面）
    """
    retry = 0
    while retry < max_retry:
        try:
            # 步骤1：检测目标（确保先找到目标）
            logger.debug(f"【顺序控制】第{retry+1}次检测 {target_name}...")
            target_screen = target_detector.capture_screen()
            if target_screen is None:
                retry += 1
                logger.warning(f"无法捕获屏幕，第{retry}次重试 {target_name}...")
                time.sleep(1)
                continue

            target_loc, target_size = target_detector.match_template(target_screen)
            if not target_loc or not target_size:
                retry += 1
                logger.warning(f"未检测到 {target_name}，第{retry}次重试（共{max_retry}次）...")
                time.sleep(get_random_interval(1, 2))
                continue

            # 步骤2：点击目标（确认目标已处理）
            controller.click(target_loc, target_size)
            logger.info(f"已点击 {target_name}，位置：{target_loc}（重试{retry}次成功）")

            # 步骤3：延迟等待界面更新（确保enter可能出现）
            enter_delay = config["enter"]["delay"]
            logger.info(f"等待 {enter_delay} 秒后检测 enter.jpg（确保在{target_name}之后）...")
            time.sleep(enter_delay)

            # 步骤4：重新捕获屏幕检测enter（关键：使用最新画面）
            enter_screen = enter_detector.capture_screen()
            if enter_screen is None:
                logger.warning("无法捕获最新屏幕，跳过enter检测")
                return True  # 目标已点击，视为部分成功

            enter_loc, enter_size = enter_detector.match_template(enter_screen)
            if enter_loc and enter_size:
                controller.click(enter_loc, enter_size)
                logger.info(f"已点击 enter.jpg（在{target_name}之后），位置：{enter_loc}")
            else:
                logger.warning(f"{target_name} 点击后未检测到 enter.jpg，跳过")

            return True  # 完整流程执行成功

        except Exception as e:
            retry += 1
            logger.error(f"{target_name} 处理失败（第{retry}次重试）：{str(e)}")
            time.sleep(1)

    logger.error(f"{target_name} 达到最大重试次数（{max_retry}次），跳过该步骤")
    return False