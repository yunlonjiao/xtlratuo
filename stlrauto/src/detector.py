import cv2
import numpy as np
import pyautogui
import os
from .utils import ROOT_DIR, logger

class ImageDetector:
    def __init__(self, region: tuple, threshold: float, template_paths: list):
        self.region = region  # (x, y, w, h)
        self.threshold = threshold
        self.templates = self._load_templates(template_paths)

    def _load_templates(self, template_paths: list) -> list:
        """加载模板并预处理"""
        templates = []
        for path in template_paths:
            full_path = os.path.join(ROOT_DIR, path)
            if not os.path.exists(full_path):
                logger.warning(f"模板不存在：{full_path}")
                continue
            # 读取灰度图并预处理
            template = cv2.imread(full_path, cv2.IMREAD_GRAYSCALE)
            if template is None:
                logger.warning(f"模板无法加载：{full_path}（可能格式错误）")
                continue
            # 轻微模糊减少细节干扰
            template = cv2.GaussianBlur(template, (3, 3), 0)
            templates.append((template, os.path.basename(full_path)))
        logger.info(f"加载模板数量：{len(templates)}")
        return templates

    def capture_screen(self) -> np.ndarray:
        """捕获最新屏幕画面（不使用缓存）"""
        for _ in range(2):  # 最多重试2次
            try:
                if self.region:
                    x, y, w, h = self.region
                    if w <= 0 or h <= 0:
                        logger.warning("无效检测区域，使用全屏截图")
                        screenshot = pyautogui.screenshot()
                    else:
                        # 强制截取指定区域最新画面
                        screenshot = pyautogui.screenshot(region=(x, y, w, h))
                else:
                    screenshot = pyautogui.screenshot()
                # 转为灰度并预处理
                screen_gray = cv2.cvtColor(np.array(screenshot), cv2.COLOR_RGB2GRAY)
                return cv2.GaussianBlur(screen_gray, (3, 3), 0)
            except Exception as e:
                logger.warning(f"屏幕捕获失败，重试：{str(e)}")
                time.sleep(0.5)
        return None

    def match_template(self, screen_gray: np.ndarray) -> tuple:
        """多尺度模板匹配（提高识别稳定性）"""
        if screen_gray is None:
            return (None, None)

        best_loc = None
        best_val = 0.0
        best_size = None
        s_h, s_w = screen_gray.shape  # 截图尺寸

        for template, name in self.templates:
            h, w = template.shape  # 模板尺寸
            if h > s_h or w > s_w:
                logger.warning(f"模板 {name} 尺寸过大，跳过")
                continue

            # 多尺度匹配（应对缩放）
            for scale in [0.9, 1.0, 1.1]:
                scaled_template = cv2.resize(
                    template, (int(w * scale), int(h * scale)),
                    interpolation=cv2.INTER_AREA
                )
                sh, sw = scaled_template.shape
                if sh > s_h or sw > s_w:
                    continue

                # 模板匹配
                res = cv2.matchTemplate(screen_gray, scaled_template, cv2.TM_CCOEFF_NORMED)
                min_val, max_val, min_loc, max_loc = cv2.minMaxLoc(res)

                # 记录最佳匹配
                if max_val > best_val and max_val >= self.threshold:
                    best_val = max_val
                    best_loc = max_loc
                    best_size = (sw, sh)
                    logger.debug(f"模板 {name}（缩放{scale}x）匹配成功，置信度：{max_val:.2f}")

        if best_loc:
            logger.info(f"最佳匹配置信度：{best_val:.2f}")
            return (best_loc, best_size)
        return (None, None)