from machine import Pin, SPI
import framebuf
import time

SCK_PIN  = 21
MOSI_PIN = 47
RST_PIN  = 45
DC_PIN   = 40
CS_PIN   = 41
BL_PIN   = 42

bl  = Pin(BL_PIN, Pin.OUT, value=0)
rst = Pin(RST_PIN, Pin.OUT)
dc  = Pin(DC_PIN, Pin.OUT)
cs  = Pin(CS_PIN, Pin.OUT, value=1)

spi = SPI(1, baudrate=10_000_000, polarity=0, phase=0, sck=Pin(SCK_PIN), mosi=Pin(MOSI_PIN), miso=Pin(19))

def write_cmd(cmd):
    cs.value(0); dc.value(0); spi.write(bytearray([cmd])); cs.value(1)

def write_data(data):
    cs.value(0); dc.value(1); spi.write(data); cs.value(1)

def init_st7789():
    rst.value(1); time.sleep_ms(50)
    rst.value(0); time.sleep_ms(50)
    rst.value(1); time.sleep_ms(150)

    write_cmd(0x01); time.sleep_ms(150)
    write_cmd(0x11); time.sleep_ms(150)
    write_cmd(0x3A); write_data(b'\x55')
    write_cmd(0x36); write_data(b'\x00')
    write_cmd(0x21)
    write_cmd(0x13)
    write_cmd(0x29); time.sleep_ms(50)

def fill_screen(color, width=240, height=240):
    write_cmd(0x2A); write_data(bytearray([0, 0, (width - 1) >> 8, (width - 1) & 0xFF]))
    write_cmd(0x2B); write_data(bytearray([0, 0, (height - 1) >> 8, (height - 1) & 0xFF]))
    write_cmd(0x2C)
    row = bytearray([color >> 8, color & 0xFF] * width)
    cs.value(0); dc.value(1)
    for _ in range(height):
        spi.write(row)
    cs.value(1)

def draw_text(text, x, y, fg, bg, scale=3):
    w, h = len(text) * 8, 8
    buf = bytearray((w * h) // 8 + 8)
    fb = framebuf.FrameBuffer(buf, w, h, framebuf.MONO_HLSB)
    fb.text(text, 0, 0, 1)

    ow, oh = w * scale, h * scale
    write_cmd(0x2A); write_data(bytearray([x >> 8, x & 0xFF, (x + ow - 1) >> 8, (x + ow - 1) & 0xFF]))
    write_cmd(0x2B); write_data(bytearray([y >> 8, y & 0xFF, (y + oh - 1) >> 8, (y + oh - 1) & 0xFF]))
    write_cmd(0x2C)

    out = bytearray(ow * oh * 2)
    idx = 0
    for r in range(h):
        for _ in range(scale):
            for c in range(w):
                col = fg if fb.pixel(c, r) else bg
                hi, lo = col >> 8, col & 0xFF
                for _ in range(scale):
                    out[idx] = hi
                    out[idx + 1] = lo
                    idx += 2
    cs.value(0); dc.value(1); spi.write(out); cs.value(1)

def display_off():
    bl.value(0)          # гасим светодиод подсветки на GPIO 42
    fill_screen(0x0000)  # очищаем память экрана в чёрный
    write_cmd(0x28)      # DISPOFF: отключаем вывод изображения
    write_cmd(0x10)      # SLPIN: переводим ST7789 в спящий режим

try:
    init_st7789()
    bl.value(1)          # включаем подсветку
    fill_screen(0x001F)
    draw_text("HELLO!", 40, 50, 0xFFFF, 0x001F, scale=3)
    draw_text("ESP32-S3", 25, 105, 0xFFE0, 0x001F, scale=3)
    draw_text("IT WORKS", 25, 160, 0x07E0, 0x001F, scale=3)
    print("Текст выведен!")
    time.sleep(3)
finally:
    display_off()