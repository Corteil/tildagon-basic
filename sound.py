"""Square-wave tones on I2S amps (MAX98357A style) on a hexpansion port.

Every sample goes to both channels, so one mono amp hears it too.
Writes stay only LEAD_MS ahead, so write() never waits for the amp.
"""
import time

RATE = 16000
LEAD_MS = 120
IBUF = 16000
CHUNK = 256
I2S_ID = 0


def open_i2s(port, pins):
    from machine import I2S
    from system.hexpansion.config import HexpansionConfig
    hs = HexpansionConfig(port).pin
    sck, ws, sd = [hs[p - 1] for p in pins]

    def make(ibuf):
        return I2S(I2S_ID, sck=sck, ws=ws, sd=sd, mode=I2S.TX, bits=16,
                   format=I2S.STEREO, rate=RATE, ibuf=ibuf)

    try:    # open small and close first: clears what a crash left behind
        make(2048).deinit()
    except Exception:
        pass
    return make(IBUF)


class Sound:
    def __init__(self, opener=open_i2s):
        self._open = opener
        self.port = 2
        self.pins = (1, 2, 3)        # HS pins: bit clock, word select, data
        self.volume = 4              # 0 to 10
        self.i2s = None
        self.left = 0                # samples still to write
        self.end = None              # when the last one will have been heard
        self.buf = bytearray(CHUNK * 4)

    def configure(self, port=None, pins=None):
        self.close()
        if port is not None:
            self.port = port
        if pins is not None:
            self.pins = pins

    def busy(self):
        return self.end is not None

    def tone(self, freq, ms):
        if self.i2s is None:
            self.i2s = self._open(self.port, self.pins)
        self.left = RATE * ms // 1000
        self.phase = 0.0
        self.step = freq / RATE
        self.written = 0
        self.start = time.ticks_ms()
        self.end = time.ticks_add(self.start, ms)
        self.pump()

    def pump(self):
        if self.end is None:
            return
        now = time.ticks_ms()
        elapsed = time.ticks_diff(now, self.start)
        amp = self.volume * self.volume * 200        # up to 20000
        buf = self.buf
        while self.left and self.written * 1000 // RATE < elapsed + LEAD_MS:
            n = min(CHUNK, self.left)
            phase, step = self.phase, self.step
            for i in range(n):
                v = amp if phase < 0.5 else -amp
                lo, hi = v & 255, (v >> 8) & 255
                j = i * 4
                buf[j] = buf[j + 2] = lo
                buf[j + 1] = buf[j + 3] = hi
                phase += step
                if phase >= 1.0:
                    phase -= 1.0
            self.phase = phase
            self.i2s.write(memoryview(buf)[:n * 4])
            self.left -= n
            self.written += n
        if not self.left and time.ticks_diff(now, self.end) >= 0:
            self.end = None

    def close(self):
        self.left = 0
        self.end = None
        if self.i2s is not None:
            try:
                self.i2s.deinit()
            except Exception:
                pass
            self.i2s = None
