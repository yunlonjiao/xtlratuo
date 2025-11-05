"""火焰任务逻辑（fireshadow.jpg + enter.jpg）"""
import time
from src.detector import ImageDetector
from src.controller import MouseController
from src.utils import logger


def run_task(config, detect_region):
    task_name = "fireshadow"
    task_config = config[task_name]
    enter_config = config["enter"]

    # 获取任务模板（索引3）
    task_template = config["templates"][task_config["template_index"]]
    logger.info(f"=== 启动 {task_name} 任务 ===")
    logger.info(f"目标模板：{task_template}，阈值：{task_config['threshold']}")

    # 初始化检测器
    task_detector = ImageDetector(
        region=detect_region,
        threshold=task_config["threshold"],
        template_paths=[task_template]
    )
    enter_detector = ImageDetector(
        region=detect_region,
        threshold=enter_config["threshold"],
        template_paths=[enter_config["template"]]
    )
    controller = MouseController(
        region=detect_region,
        move_duration=config["move_duration"],
        app_title=config["app_title"]
    )

    # 任务主循环
    last_update = time.time()
    click_count = 0
    max_clicks = 5  # 可自定义点击次数
    while click_count < max_clicks:
        # 每30秒更新窗口区域
        if time.time() - last_update > 30:
            from src.utils import get_app_window_region
            new_region = get_app_window_region(config["app_title"])
            if new_region:
                detect_region = new_region
                task_detector.region = detect_region
                enter_detector.region = detect_region
                controller.region = detect_region
                logger.info(f"窗口区域更新：{detect_region}")
            last_update = time.time()

        # 检测并点击目标
        screen_gray = task_detector.capture_screen()
        loc, size = task_detector.match_template(screen_gray)
        if loc and size:
            controller.click(loc, size)
            click_count += 1
            logger.info(f"第{click_count}次点击目标：{loc}")

            # 点击enter.jpg
            time.sleep(enter_config["delay"])
            enter_loc, enter_size = enter_detector.match_template(screen_gray)
            if enter_loc and enter_size:
                controller.click(enter_loc, enter_size)
                logger.info(f"点击enter.jpg：{enter_loc}")
            else:
                logger.warning("未找到enter.jpg")

        # 随机间隔
        from src.utils import get_random_interval
        interval = get_random_interval(
            config["check_interval"]["min"],
            config["check_interval"]["max"]
        )
        time.sleep(interval)

    logger.info(f"=== {task_name} 任务完成 ===")