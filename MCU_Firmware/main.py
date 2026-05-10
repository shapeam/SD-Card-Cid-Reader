import machine
import time
import os

PIN_CS   = 'PC11'
PIN_MOSI = 'PD2'
PIN_SCK  = 'PC12'
PIN_MISO = 'PC8'
KEY_PIN  = 'PA0'

def kill_hardware_sdio():
    try: os.umount('/sd')
    except: pass
    machine.mem32[0x40023844] &= ~(1 << 11)
    for p in [PIN_CS, PIN_MOSI, PIN_SCK, PIN_MISO]:
        machine.Pin(p, machine.Pin.IN, machine.Pin.PULL_UP)
    time.sleep_ms(50)

def send_cmd(spi, cmd, arg, crc):
    spi.write(b'\xFF')
    buf = bytearray(6)
    buf[0] = 0x40 | cmd
    buf[1] = (arg >> 24) & 0xFF
    buf[2] = (arg >> 16) & 0xFF
    buf[3] = (arg >> 8) & 0xFF
    buf[4] = arg & 0xFF
    buf[5] = crc
    spi.write(buf)
    
    for _ in range(200):
        res = spi.read(1, 0xFF)[0]
        if not (res & 0x80): return res
    return -1

def check_magic_card(spi):
    """尝试使用经典 CMD62 探测卡片是否留有篡改 CID 的后门"""
    # 1. 发送进入工厂模式的后门密钥
    res_enter = send_cmd(spi, 62, 0xEFAC62EC, 0xFF)
    if res_enter == 0x00:
        # 2. 发送解锁 CID 写权限的指令
        res_unlock = send_cmd(spi, 62, 0xEF50, 0xFF)
        # 3. 发送退出工厂模式指令 (必须关门，防止卡死)
        send_cmd(spi, 62, 0x00DECCEE, 0xFF)
        
        if res_unlock == 0x00:
            return "UNLOCKED"
        return "VENDOR_ONLY"
        
    return "LOCKED"

def read_sd_info():
    kill_hardware_sdio()
    cs = machine.Pin(PIN_CS, machine.Pin.OUT)
    cs.value(1)
    
    spi = machine.SoftSPI(baudrate=100000, polarity=0, phase=0,
                          sck=machine.Pin(PIN_SCK),
                          mosi=machine.Pin(PIN_MOSI),
                          miso=machine.Pin(PIN_MISO))
    
    cid_data, status_data, csd_data = None, None, None
    magic_status = "UNKNOWN"
    
    try:
        for _ in range(10): spi.write(b'\xFF')
        cs.value(0)
        time.sleep_ms(10)
        
        for _ in range(10):
            if send_cmd(spi, 0, 0, 0x95) == 0x01: break
            time.sleep_ms(50)
            
        send_cmd(spi, 8, 0x000001AA, 0x87)
        spi.read(4, 0xFF)
            
        for _ in range(100):
            send_cmd(spi, 55, 0, 0xFF)
            if send_cmd(spi, 41, 0x40000000, 0xFF) == 0x00: break
            time.sleep_ms(10)

        # 1. CID (CMD10)
        if send_cmd(spi, 10, 0, 0xFF) == 0x00:
            for _ in range(1000):
                if spi.read(1, 0xFF)[0] == 0xFE: break
            cid_data = spi.read(16, 0xFF)
            spi.read(2, 0xFF)
            
        # 2. CSD (CMD9)
        if send_cmd(spi, 9, 0, 0xFF) == 0x00:
            for _ in range(1000):
                if spi.read(1, 0xFF)[0] == 0xFE: break
            csd_data = spi.read(16, 0xFF)
            spi.read(2, 0xFF)

        # 3. SD Status (CMD55+ACMD13)
        if send_cmd(spi, 55, 0, 0xFF) == 0x00:
            if send_cmd(spi, 13, 0, 0xFF) == 0x00:
                for _ in range(1000):
                    if spi.read(1, 0xFF)[0] == 0xFE: break
                status_data = spi.read(64, 0xFF)
                spi.read(2, 0xFF)
                
        # 4. 后门探测 (CMD62)
        magic_status = check_magic_card(spi)

        return cid_data, status_data, csd_data, magic_status
        
    finally:
        cs.value(1)
        spi.write(b'\xFF')
        spi.deinit()

def trigger_read(pin=None):
    time.sleep_ms(50)
    if pin is not None and pin.value() == 0: return
        
    print("\n--- 开始尝试读取 TF/SD 卡 ---")
    cid, status, csd, magic = read_sd_info()
    
    if cid:
        cid_hex = "".join("%02X" % b for b in cid)
        status_hex = "".join("%02X" % b for b in status) if status else "NONE"
        csd_hex = "".join("%02X" % b for b in csd) if csd else "NONE"
        # 发送 4 个参数给电脑
        print(f"SD_INFO:{cid_hex},{status_hex},{csd_hex},{magic}")
    else:
        print("SD_INFO:ERROR")

trigger_read()
key = machine.Pin(KEY_PIN, machine.Pin.IN, machine.Pin.PULL_DOWN)
key.irq(trigger=machine.Pin.IRQ_RISING, handler=trigger_read)
print("系统就绪。请按KEY键再次读取。")