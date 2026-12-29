import math
import random
import re
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from datetime import datetime

# ====== 1. 基本參數與資料結構 ======
HOURLY_RATE = 40          # 統一每小時 40 元
MAX_CAPACITY = 20         # 期末新增 1：總車位上限 20 台
ADMIN_PWD = "20070321"    # 期末新增 2：管理員強制放行密碼

# 核心資料結構 1（字典 Dict）：目前正常停放的車輛 {"ABC-1234": 進場時間}
parking_records = {}

# 核心資料結構 2（串列 List）：期末新增 3，記錄「異常強制放行」的待補繳明細
abnormal_records = []

def generate_plate():
    letters = "".join(random.choices("ABCDEFGHIJKLMNOPQRSTUVWXYZ", k=3))
    numbers = "".join(random.choices("0123456789", k=4))
    return f"{letters}-{numbers}"

# 期末新增 4：智慧車牌自動格式化（輸入 pgb6256 或 PGB-6256 皆自動轉為 PGB-6256）
def format_plate(raw_text):
    clean = raw_text.strip().upper().replace("-", "")
    if re.match(r"^[A-Z]{3}\d{4}$", clean):
        return f"{clean[:3]}-{clean[3:]}"
    return None  # 格式不符回傳 None

class ParkingApp:
    def __init__(self, root):
        self.root = root
        self.root.title("智慧停車場管理系統")
        self.root.geometry("650x560")
        self.root.configure(bg="#f0f4f8")

        # 標題
        tk.Label(root, text="🚗 智慧停車場管理系統", font=("微軟正黑體", 18, "bold"), bg="#f0f4f8", fg="#1e293b").pack(pady=10)

        # 上方：車位即時看板
        self.status_label = tk.Label(root, text="", font=("微軟正黑體", 12, "bold"), bg="#e2e8f0", fg="#0f172a", pady=8)
        self.status_label.pack(fill="x", padx=20)

        # 中間：操作控制區
        control_frame = tk.LabelFrame(root, text="車輛進出與閘門控制", font=("微軟正黑體", 10, "bold"), bg="#f0f4f8", padx=12, pady=10)
        control_frame.pack(fill="x", padx=20, pady=10)

        # 第一排：正常車輛進出
        row1 = tk.Frame(control_frame, bg="#f0f4f8")
        row1.pack(fill="x", pady=4)

        tk.Label(row1, text="車牌號碼：", font=("微軟正黑體", 11), bg="#f0f4f8").pack(side="left")
        self.plate_entry = tk.Entry(row1, font=("Consolas", 12), width=15)
        self.plate_entry.pack(side="left", padx=8)

        tk.Button(row1, text="車輛進場", command=self.vehicle_entry, bg="#16a34a", fg="white", font=("微軟正黑體", 10, "bold"), width=10).pack(side="left", padx=5)
        tk.Button(row1, text="隨機進場", command=self.random_entry, bg="#0284c7", fg="white", font=("微軟正黑體", 10), width=10).pack(side="left", padx=5)
        tk.Button(row1, text="車輛出場", command=self.vehicle_exit, bg="#dc2626", fg="white", font=("微軟正黑體", 10, "bold"), width=10).pack(side="left", padx=5)

        # 第二排：管理員專用異常處理（需密碼驗證）
        row2 = tk.Frame(control_frame, bg="#f0f4f8")
        row2.pack(fill="x", pady=(8, 2))

        tk.Label(row2, text="管理專區：", font=("微軟正黑體", 11), bg="#f0f4f8", fg="#b45309").pack(side="left")
        tk.Button(row2, text="🔒 異常強制放行", command=self.abnormal_exit, bg="#d97706", fg="white", font=("微軟正黑體", 10, "bold"), width=15).pack(side="left", padx=8)
        self.abnormal_btn = tk.Button(row2, text="📋 查看異常紀錄 (0)", command=self.view_abnormal, bg="#475569", fg="white", font=("微軟正黑體", 10), width=18)
        self.abnormal_btn.pack(side="left", padx=5)

        # 下方：目前場內停放車輛列表
        list_label = tk.Label(root, text="📋 目前場內停放車輛列表（點擊列表可直接選取正常出場或異常放行）", font=("微軟正黑體", 10, "bold"), bg="#f0f4f8", fg="#334155")
        list_label.pack(anchor="w", padx=20, pady=(5, 2))

        table_frame = tk.Frame(root, bg="#f0f4f8")
        table_frame.pack(fill="both", expand=True, padx=20, pady=(0, 10))

        columns = ("plate", "entry_time", "duration")
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings", height=9)
        self.tree.heading("plate", text="車牌號碼")
        self.tree.heading("entry_time", text="進場時間")
        self.tree.heading("duration", text="目前已停放時間")

        self.tree.column("plate", width=160, anchor="center")
        self.tree.column("entry_time", width=220, anchor="center")
        self.tree.column("duration", width=160, anchor="center")
        self.tree.pack(fill="both", expand=True)

        # 底部：聯絡管理員資訊列
        footer_label = tk.Label(
            root,
            text="📞 聯絡管理員（24H 緊急服務專線）：04-2632-8888 ｜ 閘門感應異常請來電由管理員核對放行",
            font=("微軟正黑體", 9, "bold"),
            bg="#dbeafe",
            fg="#1e40af",
            pady=6
        )
        footer_label.pack(fill="x", padx=20, pady=(0, 12))

        self.auto_refresh()

    # 取得並自動格式化目標車牌
    def get_target_plate(self):
        selected = self.tree.selection()
        if selected:
            return self.tree.item(selected[0])["values"][0]
        raw = self.plate_entry.get()
        formatted = format_plate(raw)
        return formatted if formatted else raw.strip().upper()

    def process_entry(self, raw_plate):
        if not raw_plate.strip():
            messagebox.showwarning("提示", "請輸入車牌號碼！")
            return False

        # 自動轉大寫並補上連字號 '-'
        plate = format_plate(raw_plate)
        if not plate:
            messagebox.showerror("車牌格式錯誤", f"❌ 車牌「{raw_plate.strip()}」格式不符！\n請輸入 3 碼英文 + 4 碼數字（例如：pgb6256 或 ABC-1234）")
            return False

        if plate in parking_records:
            messagebox.showerror("阻擋入場", f"❌ 錯誤：車牌 {plate} 已經在停車場內！")
            return False

        if len(parking_records) >= MAX_CAPACITY:
            messagebox.showwarning("車位已滿", f"⛔ 停車場已達上限 ({MAX_CAPACITY} 台)，無法讓 {plate} 進場！")
            return False

        entry_time = datetime.now()
        parking_records[plate] = entry_time
        self.refresh_table()
        messagebox.showinfo("柵門開啟", f"✅ 車牌 {plate} 進場成功！\n進場時間：{entry_time.strftime('%Y-%m-%d %H:%M:%S')}")
        return True

    def vehicle_entry(self):
        raw_plate = self.plate_entry.get()
        if self.process_entry(raw_plate):
            self.plate_entry.delete(0, tk.END)

    def random_entry(self):
        plate = generate_plate()
        self.process_entry(plate)

    def vehicle_exit(self):
        plate = self.get_target_plate()
        if not plate:
            messagebox.showwarning("提示", "請輸入離場車牌號碼，或直接點擊下方列表中的車輛！")
            return

        if plate not in parking_records:
            messagebox.showerror("阻擋出場", f"❌ 錯誤：找不到車牌 {plate} 的進場紀錄！")
            return

        entry_time = parking_records[plate]
        exit_time = datetime.now()

        sim_minutes = (exit_time - entry_time).total_seconds() / 60
        hours_parked = max(1, math.ceil(sim_minutes / 60))
        total_fee = hours_parked * HOURLY_RATE

        del parking_records[plate]
        self.plate_entry.delete(0, tk.END)
        self.refresh_table()

        receipt = (
            f"車牌號碼：{plate}\n"
            f"進場時間：{entry_time.strftime('%Y-%m-%d %H:%M:%S')}\n"
            f"出場時間：{exit_time.strftime('%Y-%m-%d %H:%M:%S')}\n"
            f"總共停放：{sim_minutes:.2f} 分鐘（計費 {hours_parked} 小時）\n"
            f"----------------------------------------\n"
            f"💰 應繳費用：{total_fee} 元（每小時 {HOURLY_RATE} 元）"
        )
        messagebox.showinfo("柵門開啟 - 正常結算", receipt)

    def abnormal_exit(self):
        plate = self.get_target_plate()
        if not plate:
            messagebox.showwarning("提示", "請先在列表點選車輛，或輸入要異常放行的車牌！")
            return

        if plate not in parking_records:
            messagebox.showerror("錯誤", f"❌ 找不到車牌 {plate} 的進場紀錄，無法執行異常放行！")
            return

        pwd = simpledialog.askstring("管理員權限驗證", "此功能僅限管理員操作，請輸入管理員密碼：", show="*")
        if pwd is None:
            return
        if pwd != ADMIN_PWD:
            messagebox.showerror("權限不足", "❌ 管理員密碼錯誤！\n如需協助請撥打下方管理員專線：04-2632-8888")
            return

        reason = simpledialog.askstring("異常強制放行", f"密碼驗證通過！\n請輸入車牌【{plate}】的異常開閘原因：", initialvalue="閘門感應異常")
        if reason is None:
            return
        if not reason.strip():
            reason = "未註明異常原因"

        entry_time = parking_records[plate]
        exit_time = datetime.now()
        sim_minutes = (exit_time - entry_time).total_seconds() / 60
        hours_parked = max(1, math.ceil(sim_minutes / 60))
        unpaid_fee = hours_parked * HOURLY_RATE

        del parking_records[plate]
        abnormal_records.append({
            "plate": plate,
            "reason": reason.strip(),
            "fee": unpaid_fee,
            "time": exit_time.strftime("%H:%M:%S")
        })

        self.plate_entry.delete(0, tk.END)
        self.refresh_table()
        messagebox.showwarning("緊急開閘門通知", f"⚠️ 已手動開啟柵門放行【{plate}】！\n原因：{reason}\n待補繳金額：{unpaid_fee} 元（已寫入異常追蹤名單）")

    def view_abnormal(self):
        if not abnormal_records:
            messagebox.showinfo("異常放行紀錄", "目前沒有任何異常強制放行紀錄。")
            return

        lines = [f"共計 {len(abnormal_records)} 筆異常放行待追蹤紀錄：\n"]
        for idx, rec in enumerate(abnormal_records, 1):
            lines.append(f"{idx}. [{rec['time']}] 車牌：{rec['plate']} ｜ 原因：{rec['reason']} ｜ 待補繳：{rec['fee']} 元")

        messagebox.showinfo("異常放行追蹤清單", "\n".join(lines))

    def refresh_table(self):
        selected_plate = None
        if self.tree.selection():
            selected_plate = self.tree.item(self.tree.selection()[0])["values"][0]

        used = len(parking_records)
        remaining = MAX_CAPACITY - used
        self.status_label.config(text=f"目前車位狀態：已停 {used} / {MAX_CAPACITY} 格　｜　剩餘空位：{remaining} 格　｜　費率：{HOURLY_RATE} 元/hr")
        self.abnormal_btn.config(text=f"📋 查看異常紀錄 ({len(abnormal_records)})")

        for row in self.tree.get_children():
            self.tree.delete(row)

        now = datetime.now()
        for plate, entry_time in parking_records.items():
            mins = (now - entry_time).total_seconds() / 60
            item_id = self.tree.insert("", tk.END, values=(
                plate,
                entry_time.strftime("%Y-%m-%d %H:%M:%S"),
                f"{mins:.1f} 分鐘"
            ))
            if plate == selected_plate:
                self.tree.selection_set(item_id)

    def auto_refresh(self):
        self.refresh_table()
        self.root.after(5000, self.auto_refresh)

if __name__ == "__main__":
    root = tk.Tk()
    app = ParkingApp(root)
    root.mainloop()
