import time
from src.detector import ImageDetector
from src.controller import MouseController
from src.utils import logger


def run_task(config, detect_region):
    """运行大地任务：检测并点击 lightearth.jpg"""
    task_config = config["lightearth"]
    template_path = config["templates"][task_config["template_index"]]  # 索引4

    logger.info(f"大地任务启动（目标：{template_path}，阈值：{task_config['threshold']}）")

    detector = ImageDetector(
        region=detect_region,
        threshold=task_config["threshold"],
        template_paths=[template_path]
    )
    controller = MouseController(
        region=detect_region,
        move_duration=config["move_duration"],
        app_title=config["app_title"]
    )

    # 任务主循环（与火焰任务逻辑一致，仅日志标记不同）
    last_update_time = time.time()
    while True:
        if time.time() - last_update_time > 30:
            from src.utils import get_app_window_region
            new_region = get_app_window_region(config["app_title"])
            if new_region:
                detect_region = new_region
                detector.region = detect_region
                controller.region = detect_region
                logger.info("大地任务：窗口区域已更新")
            last_update_time = time.time()

        screen_gray = detector.capture_screen()
        loc, size = detector.match_template(screen_gray)
        if loc and size:
            controller.click(loc, size)

        from src.utils import get_random_interval
        interval = get_random_interval(
            config["check_interval"]["min"],
            config["check_interval"]["max"]
        )
        time.sleep(interval)