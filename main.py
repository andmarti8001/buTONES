import pygame
import numpy as np
import sounddevice as sd
import time

# -----------------------------------------
# CONFIG
# -----------------------------------------
OLED_WIDTH = 128
OLED_HEIGHT = 64
SCALE = 6

WINDOW_WIDTH = OLED_WIDTH * SCALE + 80
WINDOW_HEIGHT = OLED_HEIGHT * SCALE

PLAY_KEY = pygame.K_SPACE
RESTART_KEY = pygame.K_r
SAMPLE_RATE = 44100

# -----------------------------------------
# EMPTY TONE ARRAY (YOU FILL THIS)
# -----------------------------------------
# Example:
# tones = [
#     {"t": 0.0, "freq": 440, "dur": 0.1},
#     {"t": 0.5, "freq": 523, "dur": 0.1},
# ]
tones = [
	{"t": 0.4, "freq": 440, "dur": 0.1},
	{"t": 0.4, "freq": 450, "dur": 0.1},
	{"t": 0.4, "freq": 460, "dur": 0.1},
]


# -----------------------------------------
# OLED FRAMEBUFFER
# -----------------------------------------
class OLED:
    def __init__(self):
        self.buffer = np.zeros((OLED_HEIGHT, OLED_WIDTH), dtype=np.uint8)

    def clear(self):
        self.buffer[:, :] = 0

    def to_surface(self):
        expanded = np.repeat(np.repeat(self.buffer, SCALE, axis=0), SCALE, axis=1)
        surf = pygame.surfarray.make_surface(np.stack([expanded]*3, axis=-1))
        return surf


# -----------------------------------------
# AUDIO ENGINE (low latency)
# -----------------------------------------
current_freq = 0.0
tone_end_time = 0.0
amp = 0.0             # current amplitude
ATTACK = 0.005        # 3 ms
RELEASE = 0.005       # 3 ms
phase = 0.0




def audio_callback(outdata, frames, time_info, status):
    global current_freq, amp, phase

    dt = 1.0 / SAMPLE_RATE

    # update envelope
    if current_freq > 0:
        amp += dt / ATTACK
        if amp > 1.0: amp = 1.0
    else:
        amp -= dt / RELEASE
        if amp < 0: amp = 0

    # output buffer
    out = np.zeros(frames, dtype=np.float32)

    # generate sample-by-sample to avoid phase jumps
    for i in range(frames):
        # advance phase by frequency
        phase += 2 * np.pi * current_freq * dt

        # keep phase from getting huge
        if phase > 2*np.pi:
            phase -= 2*np.pi

        # generate sine
        out[i] = amp * 0.2 * np.sin(phase)

    outdata[:] = out.reshape(-1, 1)


def open_stream():
    try:
        stream = sd.OutputStream(
            samplerate=SAMPLE_RATE,
            channels=1,
            callback=audio_callback,
            blocksize=256,
            latency="low",
        )
        stream.start()
        print("Audio stream started OK")
        return stream
    except Exception as e:
        print("Audio FAILED:", e)
        print("Continuing with silent mode.")
        return None


# -----------------------------------------
# MAIN LOOP
# -----------------------------------------
def main():
    global current_freq, tone_end_time

    pygame.init()
    screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
    clock = pygame.time.Clock()

    stream = open_stream()
    oled = OLED()
    led_on = False

    start_time = time.time()

    while True:
        dt = clock.tick(60) / 1000.0
        t = time.time() - start_time

        # Handle quit
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                if stream:
                    stream.stop()
                return

        keys = pygame.key.get_pressed()

        # PLAY button (manual tone test)
        if keys[PLAY_KEY]:
            led_on = True
            current_freq = 523
        else:
            led_on = False
            # Only stop tone if not inside an event tone
            if t > tone_end_time:
                current_freq = 0

        # RESTART button
        if keys[RESTART_KEY]:
            start_time = time.time()
            t = 0.0

        # -------------------------------------
        # TONE ARRAY PROCESSING
        # -------------------------------------
        for ev in tones:
            if abs(t - ev["t"]) < 0.001:
                current_freq = ev["freq"]
                tone_end_time = t + ev["dur"]

        # Stop tone after event duration
        if t > tone_end_time and not keys[PLAY_KEY]:
            current_freq = 0

        # -------------------------------------
        # DRAW OLED (blank)
        # -------------------------------------
        oled.clear()
        oled_surface = oled.to_surface()

        # -------------------------------------
        # RENDER
        # -------------------------------------
        screen.fill((0, 0, 0))
        screen.blit(oled_surface, (0, 0))

        # LED indicator
        color = (0, 255, 0) if led_on else (0, 60, 0)
        pygame.draw.circle(screen, color, (WINDOW_WIDTH - 40, 40), 20)

        pygame.display.flip()


if __name__ == "__main__":
    main()
