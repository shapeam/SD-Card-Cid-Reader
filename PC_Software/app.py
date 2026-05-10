import serial
import serial.tools.list_ports
import threading
import json
import os
import customtkinter as ctk

# ==========================================
# 1. 数据库管理 (JSON 外置)
# ==========================================
DB_FILE = "sd_database.json"

DEFAULT_DB = {
    "exact_match": {
        "03_SD": "SanDisk (闪迪原厂正品)",
        "03_PT": "SanDisk (闪迪原厂特殊批次)",
        "1B_SM": "Samsung (三星原厂正品 / ProGrade代工)",
        "02_TM": "Toshiba / Kioxia (东芝/铠侠原厂)",
        "11_TM": "Toshiba / Kioxia (东芝/铠侠原厂)",
        "27_PH": "Phison (群联封装 - 代工 Sony, Lexar, 飞利浦等)",
        "28_BE": "Lexar / PNY / ProGrade (雷克沙主控线)",
        "41_42": "Kingston (金士顿本厂封装)",
        "45_TG": "Team Group (十铨原厂)",
        "73_BG": "Netac (朗科方案 - 注意：常被造假者抹标伪装)",
        "73_FJ": "Fuji 富士 / Hama (专属代工线)",
        "74_JE": "Transcend 创见 (Jiaelec 代工线)",
        "82_JT": "Sony 索尼 / Gobe (JangTay 台湾代工)",
        "92_JT": "Sony 索尼 / Gobe (JangTay 台湾代工)",
        "9C_LD": "Longsys (江波龙 - 雷克沙母公司)",
        "9C_SO": "Angelbird V60 / Hoodman (Longsys 江波龙代工)",
        "9C_BE": "Angelbird V90 (Longsys 江波龙顶级代工)",
        "9E_LX": "Lexar (雷克沙专属产线)",
        "9F_TI": "Transcend (创见原厂 / 沃尔玛 Blackweb 代工)",
        "1D_AD": "ADATA 威刚 / Corsair 海盗船 (威刚代工)",
        "01_PA": "Panasonic (松下原厂)",
        "31_SP": "Silicon Power (广颖电通原厂)",
        "AD_AP": "Apacer (宇瞻原厂)",
        "FF_NT": "Netac (朗科原厂专属 OID)",
        "12_??": "⚠️ Shenzhen Market (深圳华强北白片/山寨公版)",
        "00_00": "⚠️ 典型公版白片卡 (无 SDA 协会注册 ID)"
    },
    "mid_match": {
        "01": "SanDisk 闪迪 / Panasonic 松下",
        "02": "Toshiba/Kioxia 东芝/铠侠 特定型号",
        "03": "SanDisk 闪迪 / Panasonic 工业级",
        "06": "Ritek 铼德",
        "08": "Silicon Power 广颖电通",
        "09": "ATP Electronics 工业存储",
        "12": "⚠️ Shenzhen Market 深圳市场公版/杂牌",
        "13": "Kingmax 胜创 / Kingston 金士顿代工",
        "18": "Infineon 英飞凌工业级",
        "19": "Dynacard",
        "1A": "PQI 劲永",
        "1B": "Samsung 三星代工方案",
        "27": "Phison 群联广泛代工方案",
        "28": "Lexar 雷克沙主控线 / Barun",
        "30": "SanDisk 闪迪变体工厂",
        "31": "Silicon Power 广颖电通",
        "33": "STMicroelectronics 意法半导体",
        "41": "Kingston 金士顿代工",
        "45": "Team Group 十铨代工线",
        "51": "STEC 工业存储",
        "5D": "SwissBit 瑞士工业存储",
        "61": "Netlist 企业级存储",
        "63": "Cactus Technologies 工业存储",
        "6F": "Platinum / STMicroelectronics",
        "73": "Netac 朗科 / Fuji 富士 / 方案商",
        "74": "Samsung EVO主控 / Jiaelec代工",
        "76": "Patriot 博帝 / Longsys 代工",
        "82": "JangTay 台湾代工 (常见代工Sony)",
        "83": "Netcom",
        "84": "Strontium 新加坡存储",
        "88": "Pretec 希旺科技",
        "89": "Longsys 江波龙 / Team 十铨",
        "92": "JangTay 台湾代工方案",
        "9C": "Longsys 江波龙 / Kingston 定制线",
        "9E": "Lexar 雷克沙代工产线",
        "9F": "Transcend 创见专属封装线",
        "AD": "Apacer 宇瞻 / ADATA 威刚",
        "BC": "Biwin 佰维代工",
        "DD": "Delkin Devices 工业存储",
        "FE": "SK hynix SK海力士部分产品",
        "FF": "Netac 朗科产线"
    },
    "oid_match": {
        "SD": "⚠️ 疑似假冒 SanDisk (硬件 MID 不符!)",
        "SM": "⚠️ 疑似假冒 Samsung (硬件 MID 不符!)",
        "TM": "使用 Toshiba 方案的小厂拼装卡",
        "PH": "使用 Phison 主控的小厂拼装卡",
        "CE": "Toshiba 东芝旧标识",
        "01": "SanDisk 闪迪 (特殊变体)",
        "1b": "SanDisk 闪迪 (特殊变体)",
        "1B": "SanDisk 闪迪 (特殊变体)"
    }
}

def load_database():
    if not os.path.exists(DB_FILE):
        with open(DB_FILE, 'w', encoding='utf-8') as f:
            json.dump(DEFAULT_DB, f, indent=4, ensure_ascii=False)
        return DEFAULT_DB
    with open(DB_FILE, 'r', encoding='utf-8') as f:
        return json.load(f)

# ==========================================
# 2. 解码逻辑
# ==========================================
def decode_speed_class(status_hex):
    if status_hex == "NONE" or len(status_hex) != 128: return "未能读取到速度等级"
    status_bytes = bytes.fromhex(status_hex)
    classes = []
    sc = status_bytes[8]
    if sc == 1: classes.append("Class 2")
    elif sc == 2: classes.append("Class 4")
    elif sc == 3: classes.append("Class 6")
    elif sc == 4: classes.append("Class 10")
    uhs_grade = status_bytes[14] >> 4
    if uhs_grade == 1: classes.append("UHS-I U1")
    elif uhs_grade == 3: classes.append("UHS-I U3")
    v_class = status_bytes[15]
    if v_class == 0x06: classes.append("V6")
    elif v_class == 0x0A: classes.append("V10")
    elif v_class == 0x1E: classes.append("V30")
    elif v_class == 0x3C: classes.append("V60")
    elif v_class == 0x5A: classes.append("V90")
    a_class = status_bytes[21] & 0x0F
    if a_class == 1: classes.append("A1")
    elif a_class == 2: classes.append("A2")
    return " | ".join(classes) if classes else "标准卡 (无高速标识)"

def decode_csd(csd_hex):
    if csd_hex == "NONE" or len(csd_hex) != 32: return "未知容量", "未知状态"
    csd = bytes.fromhex(csd_hex)
    csd_ver = csd[0] >> 6
    capacity_bytes = 0
    if csd_ver == 0:
        read_bl_len = csd[5] & 0x0F
        c_size = ((csd[6] & 0x03) << 10) | (csd[7] << 2) | (csd[8] >> 6)
        c_size_mult = ((csd[9] & 0x03) << 1) | (csd[10] >> 7)
        capacity_bytes = (c_size + 1) * (1 << (c_size_mult + 2)) * (1 << read_bl_len)
    elif csd_ver == 1:
        c_size = ((csd[7] & 0x3F) << 16) | (csd[8] << 8) | csd[9]
        capacity_bytes = (c_size + 1) * 512 * 1024

    if capacity_bytes > 0:
        gb_commercial = capacity_bytes / (1000**3)
        gb_actual = capacity_bytes / (1024**3)
        capacity_str = f"{gb_commercial:.1f} GB (电脑显示约 {gb_actual:.1f} GB)"
    else: capacity_str = "容量解析失败"

    tmp_wp = (csd[14] >> 4) & 0x01
    perm_wp = (csd[14] >> 5) & 0x01
    if perm_wp: health_str = "⚠️ 寿命耗尽 (底层永久只读锁死！)"
    elif tmp_wp: health_str = "⚠️ 异常卡 (被主控设置为临时只读状态)"
    else: health_str = "✅ 健康 (未触发硬件写保护机制)"
    return capacity_str, health_str

def parse_card_data(data_str, db):
    try:
        cid_hex, status_hex, csd_hex, magic_status = data_str.split(",")
        
        cid_bytes = bytes.fromhex(cid_hex)
        mid = cid_bytes[0]
        mid_hex_str = f"{mid:02X}" # 用于查字典
        oid = cid_bytes[1:3].decode('ascii', errors='ignore')
        pnm = cid_bytes[3:8].decode('ascii', errors='ignore')
        prv = f"{cid_bytes[8] >> 4}.{cid_bytes[8] & 0x0F}"
        psn = int.from_bytes(cid_bytes[9:13], 'big')
        year = (((cid_bytes[13] & 0x0F) << 4) | (cid_bytes[14] >> 4)) + 2000
        month = cid_bytes[14] & 0x0F
        month_str = "未知" if month == 0 or month > 12 else f"{month}月"

        # 查询数据库
        exact_key = f"{mid_hex_str}_{oid}"
        if exact_key in db["exact_match"]: oem_guess = db["exact_match"][exact_key]
        elif mid_hex_str in db["mid_match"]: oem_guess = f"{db['mid_match'][mid_hex_str]} (贴牌 OID: {oid})"
        elif oid in db["oid_match"]: oem_guess = db["oid_match"][oid]
        else: oem_guess = f"未知晶圆厂或杂牌 (MID: 0x{mid_hex_str}, OID: {oid})"

        capacity, health = decode_csd(csd_hex)
        
        if magic_status == "LOCKED": magic_str = "🔒 固化只读 (正常正品卡防篡改)"
        elif magic_status == "UNLOCKED": magic_str = "🔓 发现工厂后门 (魔法卡！支持伪造CID)"
        elif magic_status == "VENDOR_ONLY": magic_str = "⚠️ 响应后门指令但拒绝修改 (疑似修复卡)"
        else: magic_str = "未知"

        report = (
            f"【基础识别信息】\n"
            f"制造商ID (MID) : 0x{mid_hex_str}\n"
            f"OEM/品牌代号   : {oid}\n"
            f"内部产品名(PNM): {pnm}\n"
            f"固件版本 (PRV) : V{prv}\n"
            f"产品序列号     : {psn}\n"
            f"出厂日期       : {year}年 {month_str}\n\n"
            f"估测生产厂家: {oem_guess}\n\n"
            f"【性能与健康状态】\n"
            f"物理真实容量: {capacity}\n"
            f"速度标准标识: {decode_speed_class(status_hex)}\n"
            f"健康寿命状况: {health}\n"
            f"CID 读写权限: {magic_str}\n"
        )
        return report
    except Exception as e:
        return f"数据解析错误: {e}"

# ==========================================
# 3. GUI 界面与后台线程
# ==========================================
class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("SD/TF硬件底层信息读取工具")
        self.geometry("600x650")
        ctk.set_appearance_mode("System")
        ctk.set_default_color_theme("blue")

        self.db = load_database()
        self.serial_thread = None
        self.is_running = True

        # UI 布局
        self.header = ctk.CTkLabel(self, text="请插入TF/SD卡，并按下开发板上的KEY键", font=("Microsoft YaHei", 18, "bold"))
        self.header.pack(pady=(20, 10))

        self.status_label = ctk.CTkLabel(self, text="正在寻找检测设备...", text_color="orange", font=("Microsoft YaHei", 14))
        self.status_label.pack(pady=5)

        self.textbox = ctk.CTkTextbox(self, width=550, height=450, font=("Consolas", 14))
        self.textbox.pack(pady=10)
        self.textbox.insert("0.0", "等待接收数据...\n(提示: 每次检测新卡前，请先拔出TF/SD卡再重新插入！)")
        self.textbox.configure(state="disabled")

        self.footer = ctk.CTkLabel(self, text=f"数据库外置: {DB_FILE} (可随时用记事本修改)", font=("Microsoft YaHei", 12), text_color="gray")
        self.footer.pack(pady=5)

        # 启动后台监听线程
        self.serial_thread = threading.Thread(target=self.serial_listener, daemon=True)
        self.serial_thread.start()

    def update_ui_text(self, text, status_text=None, status_color=None):
        if status_text:
            self.status_label.configure(text=status_text, text_color=status_color)
        if text:
            self.textbox.configure(state="normal")
            self.textbox.delete("0.0", "end")
            self.textbox.insert("0.0", text)
            self.textbox.configure(state="disabled")

    def serial_listener(self):
        ser = None
        while self.is_running:
            try:
                # 自动寻找串口
                if ser is None:
                    ports = serial.tools.list_ports.comports()
                    for port in ports:
                        if "USB" in port.description or "串行" in port.description:
                            ser = serial.Serial(port.device, 115200, timeout=1)
                            self.after(0, self.update_ui_text, None, f"✅ 设备已连接 ({port.device})", "green")
                            break
                    if ser is None:
                        time.sleep(1)
                        continue

                # 读取数据
                line = ser.readline().decode('utf-8', errors='ignore').strip()
                if line.startswith("SD_INFO:"):
                    data = line.split(":", 1)[1]
                    if data == "ERROR":
                        self.after(0, self.update_ui_text, "❌ 读取失败！\n\n原因可能是：\n1. 卡片未插紧\n2. 硬件仍被占用 (请拔出TF/SD卡，重新插入一次)\n3. 卡片已严重损坏", None, None)
                    else:
                        self.db = load_database() # 每次读取时热加载最新数据库
                        report = parse_card_data(data, self.db)
                        self.after(0, self.update_ui_text, report, None, None)

            except Exception:
                if ser:
                    ser.close()
                    ser = None
                self.after(0, self.update_ui_text, None, "⚠️ 设备已断开，正在重新寻找...", "orange")
                import time
                time.sleep(1)

if __name__ == "__main__":
    app = App()
    app.mainloop()