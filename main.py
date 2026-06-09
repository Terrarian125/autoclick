import tkinter as tk
from tkinter import ttk
from pynput.mouse import Controller as MouseController, Button
from pynput.keyboard import Controller as KeyController, Key, Listener
import threading
import time
import json
import os

DATA_DIR = os.path.join(os.path.expanduser("~"), ".rendatool")
os.makedirs(DATA_DIR, exist_ok=True)  # フォルダーがなければ自動作成
SETTINGS_FILE = os.path.join(DATA_DIR, "settings.json")

mouse = MouseController()
keyboard_controller = KeyController()  # キー操作用のコントローラーを追加
running = False
click_count = 0
current_cps = 0

start_key_name = "f6"
stop_key_name = "f7"

capturing_start = False
capturing_stop = False


def save_settings():
    data = {
        "start_key": start_key_name,
        "stop_key": stop_key_name,
        "interval": interval_var.get(),
        "left": left_var.get(),
        "right": right_var.get(),
        "middle": middle_var.get(),
        "shift_hold": shift_var.get(),      # 設定の保存を追加
        "ctrl_hold": ctrl_var.get(),        # 設定の保存を追加
        "topmost": topmost_var.get()
    }

    with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)


def load_settings():
    global start_key_name, stop_key_name

    try:
        with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)

        start_key_name = data.get("start_key", "f6")
        stop_key_name = data.get("stop_key", "f7")

        interval_var.set(str(data.get("interval", "10")))
        left_var.set(data.get("left", True))
        right_var.set(data.get("right", False))
        middle_var.set(data.get("middle", False))
        shift_var.set(data.get("shift_hold", False))  # 設定の読み込みを追加
        ctrl_var.set(data.get("ctrl_hold", False))    # 設定の読み込みを追加
        topmost_var.set(data.get("topmost", False))

    except Exception:
        pass


def update_labels():
    start_key_label.config(text=f"開始キー: {start_key_name}")
    stop_key_label.config(text=f"停止キー: {stop_key_name}")


def click_loop():
    global running, click_count

    # スタート時にチェックが入っていればキーを押しっぱなしにする
    if shift_var.get():
        keyboard_controller.press(Key.shift)
    if ctrl_var.get():
        keyboard_controller.press(Key.ctrl)

    try:
        while running:
            try:
                interval_ms = max(1, int(interval_var.get()))
            except ValueError:
                interval_ms = 10

            if left_var.get():
                mouse.click(Button.left)
                click_count += 1

            if right_var.get():
                mouse.click(Button.right)
                click_count += 1

            if middle_var.get():
                mouse.click(Button.middle)
                click_count += 1

            time.sleep(interval_ms / 1000)
    finally:
        # ループを抜けた時（停止時）、あるいはエラー終了時に確実にキーを離す
        if shift_var.get():
            keyboard_controller.release(Key.shift)
        if ctrl_var.get():
            keyboard_controller.release(Key.ctrl)


def start_clicking():
    global running

    if running:
        return

    running = True
    status_label.config(text="状態: 実行中")

    threading.Thread(target=click_loop, daemon=True).start()


def stop_clicking():
    global running

    running = False
    status_label.config(text="状態: 停止")


def cps_loop():
    global click_count, current_cps

    while True:
        time.sleep(1)
        current_cps = click_count
        click_count = 0

        try:
            cps_label.config(text=f"CPS: {current_cps}")
        except:
            pass


def begin_capture_start():
    global capturing_start
    capturing_start = True
    start_key_label.config(text="開始キー: キーを押してください")


def begin_capture_stop():
    global capturing_stop
    capturing_stop = True
    stop_key_label.config(text="停止キー: キーを押してください")


def key_to_name(key):
    try:
        return key.char.lower()
    except:
        try:
            return key.name.lower()
        except:
            return str(key).lower()


def on_key_press(key):
    global capturing_start, capturing_stop
    global start_key_name, stop_key_name

    name = key_to_name(key)

    if capturing_start:
        start_key_name = name
        capturing_start = False
        update_labels()
        save_settings()
        return

    if capturing_stop:
        stop_key_name = name
        capturing_stop = False
        update_labels()
        save_settings()
        return

    if start_key_name == stop_key_name:
        if name == start_key_name:
            if running:
                stop_clicking()
            else:
                start_clicking()
        return

    if name == start_key_name:
        start_clicking()

    if name == stop_key_name:
        stop_clicking()


def update_topmost():
    root.attributes("-topmost", topmost_var.get())
    save_settings()


def listener_thread():
    listener = Listener(on_press=on_key_press)
    listener.start()
    listener.join()


def on_close():
    save_settings()
    root.destroy()


root = tk.Tk()
root.title("連打ツール")
root.geometry("400x480")  # チェックボックスが増えたため、縦幅を少し広げました

left_var = tk.BooleanVar(value=True)
right_var = tk.BooleanVar()
middle_var = tk.BooleanVar()
shift_var = tk.BooleanVar()  # 新設
ctrl_var = tk.BooleanVar()   # 新設
topmost_var = tk.BooleanVar()
interval_var = tk.StringVar(value="10")

ttk.Label(root, text="連打間隔(ms)").pack(pady=5)
ttk.Entry(root, textvariable=interval_var).pack()

start_key_label = ttk.Label(root, text="開始キー: f6")
start_key_label.pack(pady=5)

ttk.Button(
    root,
    text="開始キー変更",
    command=begin_capture_start
).pack()

stop_key_label = ttk.Label(root, text="停止キー: f7")
stop_key_label.pack(pady=5)

ttk.Button(
    root,
    text="停止キー変更",
    command=begin_capture_stop
).pack()

ttk.Checkbutton(root, text="左クリック", variable=left_var).pack(anchor="w", padx=20)
ttk.Checkbutton(root, text="右クリック", variable=right_var).pack(anchor="w", padx=20)
ttk.Checkbutton(root, text="中クリック", variable=middle_var).pack(anchor="w", padx=20)

# キー固定用のチェックボックス UIの追加
ttk.Checkbutton(root, text="Shiftキーを押しっぱなしにする", variable=shift_var, command=save_settings).pack(anchor="w", padx=20)
ttk.Checkbutton(root, text="Ctrlキーを押しっぱなしにする", variable=ctrl_var, command=save_settings).pack(anchor="w", padx=20)

ttk.Checkbutton(
    root,
    text="常に最前面",
    variable=topmost_var,
    command=update_topmost
).pack(anchor="w", padx=20, pady=10)

ttk.Button(
    root,
    text="スタート",
    command=start_clicking
).pack(fill="x", padx=20, pady=5)

ttk.Button(
    root,
    text="ストップ",
    command=stop_clicking
).pack(fill="x", padx=20, pady=5)

status_label = ttk.Label(root, text="状態: 停止")
status_label.pack(pady=10)

cps_label = ttk.Label(root, text="CPS: 0")
cps_label.pack()

load_settings()
update_labels()
update_topmost()

threading.Thread(target=listener_thread, daemon=True).start()
threading.Thread(target=cps_loop, daemon=True).start()

root.protocol("WM_DELETE_WINDOW", on_close)
root.mainloop()