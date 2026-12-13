import board
import busio
import digitalio
import time
import wifi
import socketpool
import ssl
import adafruit_requests
import asyncio

# إعدادات الشبكة وبيلينك
WIFI_SSID = ""
WIFI_PASSWORD = ""
BLYNK_TOKEN = ""

BLYNK_URL_COUNT = f"http://blynk.cloud/external/api/update?token={BLYNK_TOKEN}&v1="
BLYNK_URL_RED = f"http://blynk.cloud/external/api/update?token={BLYNK_TOKEN}&v3="
BLYNK_URL_GREEN = f"http://blynk.cloud/external/api/update?token={BLYNK_TOKEN}&v4="
BLYNK_URL_READ_AI = f"http://blynk.cloud/external/api/get?token={BLYNK_TOKEN}&v2"

MAX_CAPACITY = 5
sensor_passengers = 0
current_passengers = 0
ai_count = 0

print("Connecting to Wi-Fi...")
try:
    wifi.radio.connect(WIFI_SSID, WIFI_PASSWORD)
    print("Wi-Fi Connected!")
except Exception as e:
    print("Wi-Fi Error:", e)

i2c = busio.I2C(board.GP5, board.GP4)
LCD_ADDRESS = 0x3E

def lcd_command(cmd):
    while not i2c.try_lock():
        pass
    try:
        i2c.writeto(LCD_ADDRESS, bytes([0x00, cmd]))
    finally:
        i2c.unlock()
    time.sleep(0.005)

def lcd_write(text):
    while not i2c.try_lock():
        pass
    try:
        for char in text:
            i2c.writeto(LCD_ADDRESS, bytes([0x40, ord(char)]))
    finally:
        i2c.unlock()

def lcd_clear():
    lcd_command(0x01)
    time.sleep(0.05)

def lcd_set_cursor(line, col):
    if line == 0:
        addr = 0x80 + col
    else:
        addr = 0xC0 + col
    lcd_command(addr)

lcd_command(0x38)
lcd_command(0x0C)
lcd_clear()
lcd_write("System Booting..")

led_red = digitalio.DigitalInOut(board.GP12)
led_red.direction = digitalio.Direction.OUTPUT

led_green = digitalio.DigitalInOut(board.GP13)
led_green.direction = digitalio.Direction.OUTPUT

buzzer = digitalio.DigitalInOut(board.GP14)
buzzer.direction = digitalio.Direction.OUTPUT

ir_entry = digitalio.DigitalInOut(board.GP20)
ir_entry.direction = digitalio.Direction.INPUT
ir_entry.pull = digitalio.Pull.UP

ir_exit = digitalio.DigitalInOut(board.GP21)
ir_exit.direction = digitalio.Direction.INPUT
ir_exit.pull = digitalio.Pull.UP

async def thread_1_sensors():
    global sensor_passengers
    movement_state = 0
    while True:
        s1_blocked = not ir_entry.value
        s2_blocked = not ir_exit.value
        
        if movement_state == 0:
            if s1_blocked and not s2_blocked:
                movement_state = 1
            elif s2_blocked and not s1_blocked:
                movement_state = 2
        elif movement_state == 1:
            if s2_blocked:
                sensor_passengers = sensor_passengers + 1
                movement_state = 3
            elif not s1_blocked:
                movement_state = 0
        elif movement_state == 2:
            if s1_blocked:
                if sensor_passengers > 0:
                    sensor_passengers = sensor_passengers - 1
                movement_state = 3
            elif not s2_blocked:
                movement_state = 0
        elif movement_state == 3:
            if not s1_blocked and not s2_blocked:
                movement_state = 0
        await asyncio.sleep(0.01)

async def thread_2_system():
    global current_passengers, sensor_passengers, ai_count
    pool = socketpool.SocketPool(wifi.radio)
    requests = adafruit_requests.Session(pool, ssl.create_default_context())
    
    print("System started, syncing with last cloud value...")
        
    last_count = -1
    last_red = -1
    last_green = -1
    sync_timer = 0
    lcd_clear()
    
    while True:
        if sync_timer >= 4:
            try:
                response = requests.get(BLYNK_URL_READ_AI, timeout=2)
                raw_text = response.text
                response.close()
                ai_text = raw_text.strip().replace('[', '').replace(']', '').replace('"', '')
                
                if ai_text.isdigit():
                    ai_count = int(ai_text)
                else:
                    print("Blynk Returned Invalid Data:", raw_text)
            except Exception as e:
                print("Cloud Sync Error:", e)
            
            sync_timer = 0
            
        sync_timer += 1
                
        # حساب الفارق اللحظي للمقارنة
        diff = abs(sensor_passengers - ai_count)
        
        # تطبيق قواعد الأولوية الجديدة
        if diff >= 7:
            current_passengers = ai_count
            status_text = "Cam-Pri"
        elif diff > 2:
            current_passengers = sensor_passengers
            status_text = "IR-Correct"
        else:
            current_passengers = ai_count
            status_text = "Normal"
            
        # حالة الامتلاء تطغى على أي نص حالة آخر
        if current_passengers >= MAX_CAPACITY:
            status_text = "FULL!"
        
        # التحكم في تنبيهات الهاردوير
        if current_passengers >= MAX_CAPACITY:
            led_red.value = True
            led_green.value = False
            buzzer.value = True
        else:
            led_red.value = False
            led_green.value = True
            buzzer.value = False
            
        # تحديث شاشة الـ LCD
        lcd_set_cursor(0, 0)
        lcd_write(f"CAM:{ai_count}   IR:{sensor_passengers}  ")
        lcd_set_cursor(1, 0)
        
        # التنسيق اليدوي لضمان مسح الحروف القديمة (16 حرف كحد أقصى) لتوافق البيكو
        line2 = f"Tot:{current_passengers} {status_text}"
        if len(line2) < 16:
            line2 = line2 + " " * (16 - len(line2))
            
        lcd_write(line2)
        
        # تحديث بيلينك
        current_red_val = 1 if led_red.value else 0
        current_green_val = 1 if led_green.value else 0
        
        if (current_passengers != last_count or current_red_val != last_red or current_green_val != last_green):
            try:
                if current_passengers != last_count:
                    response = requests.get(BLYNK_URL_COUNT + str(current_passengers), timeout=2)
                    response.close()
                    last_count = current_passengers
                if current_red_val != last_red:
                    response = requests.get(BLYNK_URL_RED + str(current_red_val), timeout=2)
                    response.close()
                    last_red = current_red_val
                if current_green_val != last_green:
                    response = requests.get(BLYNK_URL_GREEN + str(current_green_val), timeout=2)
                    response.close()
                    last_green = current_green_val
            except Exception as e:
                print("Cloud Update Error:", e)
                
        await asyncio.sleep(0.5)

async def main():
    task1 = asyncio.create_task(thread_1_sensors())
    task2 = asyncio.create_task(thread_2_system())
    await asyncio.gather(task1, task2)

asyncio.run(main())
