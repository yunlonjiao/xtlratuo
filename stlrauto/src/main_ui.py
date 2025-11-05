import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import threading
import time
from src.utils import (
    load_config, init_logger, get_app_window_region,
    click_target_and_enter, get_random_interval
)
from src.detector import ImageDetector
from src.controller import MouseController


class AutoOperationUI:
    def __init__(self, root):
        self.root = root
        self.root.title("自动操作工具")
        self.root.geometry("600x500")
        self.root.resizable(False, False)

        # 状态变量
        self.is_running = False
        self.config = load_config("settings.yaml")
        self.logger = init_logger()
        self.selected_mode = tk.StringVar(value="")

        # 创建界面
        self._create_widgets()

    def _create_widgets(self):
        # 1. 模式选择
        mode_frame = ttk.LabelFrame(self.root, text="选择运行模式")
        mode_frame.pack(fill="x", padx=20, pady=10)

        modes = [("火焰模式", "fireshadow"), ("大地模式", "lightearth"), ("水风模式", "waterwind")]
        for text, value in modes:
            ttk.Radiobutton(
                mode_frame, text=text, variable=self.selected_mode, value=value
            ).pack(anchor="w", padx=20, pady=5)

        # 2. 控制按钮
        btn_frame = ttk.Frame(self.root)
        btn_frame.pack(fill="x", padx=20, pady=10)

        self.start_btn = ttk.Button(
            btn_frame, text="开始运行", command=self.start_operation, width=15
        )
        self.start_btn.pack(pady=5)

        # 3. 日志显示
        log_frame = ttk.LabelFrame(self.root, text="运行日志")
        log_frame.pack(fill="both", expand=True, padx=20, pady=10)

        self.log_text = scrolledtext.ScrolledText(
            log_frame, wrap=tk.WORD, state="disabled", font=("Consolas", 9)
        )
        self.log_text.pack(fill="both", expand=True, padx=5, pady=5)

        # 日志重定向
        self.log_handler = self._create_log_handler()
        self.logger.add(self.log_handler, format="{time:HH:mm:ss} | {message}")

    def _create_log_handler(self):
        """日志显示到UI"""
        def sink(message):
            self.log_text.config(state="normal")
            self.log_text.insert(tk.END, message.strip() + "\n")
            self.log_text.see(tk.END)
            self.log_text.config(state="disabled")
        return sink

    def start_operation(self):
        """启动运行线程"""
        if self.is_running:
            messagebox.showwarning("提示", "任务正在运行中！")
            return

        mode = self.selected_mode.get()
        if not mode:
            messagebox.showwarning("提示", "请选择运行模式！")
            return

        self.is_running = True
        self.start_btn.config(text="运行中...", state="disabled")
        self.logger.info(f"已选择【{mode}】模式，开始执行流程...")

        threading.Thread(
            target=self._run_operation, args=(mode,), daemon=True
        ).start()

    def _run_operation(self, mode):
        """执行完整流程（严格顺序）"""
        try:
            app_title = self.config["app_title"]
            move_duration = self.config["move_duration"]

            # 步骤1：点击go.jpg
            self.logger.info("\n===== 开始点击 go.jpg =====【顺序：go → enter】")
            detect_region = get_app_window_region(app_title)
            go_detector = ImageDetector(
                region=detect_region,
                threshold=self.config["threshold"],
                template_paths=[self.config["templates"][1]]
            )
            enter_detector = ImageDetector(
                region=detect_region,
                threshold=self.config["enter"]["threshold"],
                template_paths=[self.config["enter"]["template"]]
            )
            click_target_and_enter(
                self.config, go_detector,
                MouseController(detect_region, move_duration, app_title),
                enter_detector,
                "go.jpg", self.config["templates"][1],
                max_retry=3
            )
            time.sleep(get_random_interval(1, 2))

            # 步骤2：点击explore.jpg
            self.logger.info("\n===== 开始点击 explore.jpg =====【顺序：explore → enter】")
            detect_region = get_app_window_region(app_title)  # 刷新区域
            explore_detector = ImageDetector(
                region=detect_region,
                threshold=self.config["threshold"],
                template_paths=[self.config["templates"][2]]
            )
            click_target_and_enter(
                self.config, explore_detector,
                MouseController(detect_region, move_duration, app_title),
                enter_detector,
                "explore.jpg", self.config["templates"][2],
                max_retry=3
            )
            time.sleep(get_random_interval(1, 2))

            # 步骤3：点击目标模式（如waterwind）
            self.logger.info(f"\n===== 开始点击 {mode} =====【顺序：{mode} → enter】")
            detect_region = get_app_window_region(app_title)  # 刷新区域
            task_config = self.config[mode]
            task_detector = ImageDetector(
                region=detect_region,
                threshold=task_config["threshold"],
                template_paths=[self.config["templates"][task_config["template_index"]]]
            )
            click_target_and_enter(
                self.config, task_detector,
                MouseController(detect_region, move_duration, app_title),
                enter_detector,
                mode, self.config["templates"][task_config["template_index"]],
                max_retry=3
            )

            self.logger.info("\n===== 全部操作完成 =====")

        except Exception as e:
            self.logger.error(f"操作异常：{str(e)}")
        finally:
            self._stop_operation()

    def _stop_operation(self):
        """恢复UI状态"""
        self.is_running = False
        self.root.after(0, lambda: self.start_btn.config(text="开始运行", state="normal"))


def show_ui():
    """启动UI"""
    root = tk.Tk()
    app = AutoOperationUI(root)
    root.mainloop()