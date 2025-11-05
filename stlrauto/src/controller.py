import pyautogui
import time
import random
import pygetwindow as gw
from .utils import logger

# 禁用安全模式
pyautogui.FAILSAFE = False
pyautogui.PAUSE = 0.01

class MouseController:
    def __init__(self, region: tuple, move_duration: float, app_title: str):
        self.region = region  # (x, y, w, h)
        self.move_duration = move_duration
        self.app_title = app_title
        self.screen_width, self.screen_height = pyautogui.size()
        self.window = None  # 缓存窗口对象

    def _find_window(self):
        """查找目标窗口"""
        try:
            windows = gw.getWindowsWithTitle(self.app_title)
            return windows[0] if windows else None
        except Exception as e:
            logger.error(f"查找窗口失败：{str(e)}")
            return None

    def _activate_window(self):
        """激活窗口至前台"""
        try:
            if not self.window:
                self.window = self._find_window()
            if not self.window:
                return

            # 恢复最小化窗口
            if hasattr(self.window, 'isMinimized') and self.window.isMinimized:
                self.window.restore()
                time.sleep(0.5)
            elif hasattr(self.window, 'minimized') and self.window.minimized:
                self.window.restore()
                time.sleep(0.5)

            # 多次激活尝试
            for _ in range(2):
                self.window.activate()
                time.sleep(0.3)
                active_window = gw.getActiveWindow()
                if active_window and self.app_title in active_window.title:
                    return

            # 移动窗口强制聚焦
            self.window.moveTo(self.screen_width // 4, self.screen_height // 4)
            self.window.activate()
            time.sleep(0.5)
        except Exception as e:
            logger.warning(f"窗口激活失败：{str(e)}")

    def _human_move(self, target_x: float, target_y: float):
        """模拟人类鼠标移动"""
        start_x, start_y = pyautogui.position()
        distance = ((target_x - start_x)**2 + (target_y - start_y)** 2)**0.5
        real_duration = max(self.move_duration, distance / 1200)
        steps = int(real_duration * 50)

        for step in range(steps):
            progress = step / steps
            progress = 1 - (1 - progress)** 3  # 缓动函数
            current_x = start_x + (target_x - start_x) * progress
            current_y = start_y + (target_y - start_y) * progress
            current_x += random.uniform(-1.5, 1.5)
            current_y += random.uniform(-1.5, 1.5)
            current_x = max(0, min(self.screen_width - 1, current_x))
            current_y = max(0, min(self.screen_height - 1, current_y))
            pyautogui.moveTo(current_x, current_y, duration=0.02)
        pyautogui.moveTo(target_x, target_y, duration=0.05)

    def click(self, loc: tuple, size: tuple) -> None:
        """执行点击操作"""
        try:
            x, y = loc
            w, h = size

            # 计算中心坐标
            center_x_region = x + w // 2 + random.uniform(-2, 2)
            center_y_region = y + h // 2 + random.uniform(-2, 2)

            # 转换为屏幕坐标
            if self.region:
                center_x = self.region[0] + center_x_region
                center_y = self.region[1] + center_y_region
            else:
                center_x = center_x_region
                center_y = center_y_region

            # 激活窗口
            self._activate_window()

            # 移动并点击
            self._human_move(center_x, center_y)
            time.sleep(random.uniform(0.08, 0.15))

            button = "left" if random.random() < 0.95 else "right"
            pyautogui.click(
                x=center_x, y=center_y, button=button,
                interval=random.uniform(0.02, 0.05)
            )
            logger.info(f"点击成功：({int(center_x)}, {int(center_y)})，按钮：{button}")
            time.sleep(random.uniform(0.03, 0.08))

        except Exception as e:
            logger.error(f"点击失败：{str(e)}")