"""Capture a game driver window at 30 fps with default-speaker loopback audio.

Uses the temporary capture packages (mss, soundcard, pycaw, imageio-ffmpeg).
The game runtime and the release contents are not modified.
"""
from __future__ import annotations

import argparse
import ctypes
from ctypes import wintypes
from pathlib import Path
import subprocess
import tempfile
import threading
import time
import wave

import imageio_ffmpeg
import mss
import numpy as np
from pycaw.pycaw import AudioUtilities
import soundcard as sc

# The capture must work in physical pixels; a scaled desktop otherwise offsets
# the crop and pulls the window frame into the recording.
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    try:
        ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass

ROOT = Path(__file__).resolve().parents[1]
GAME_TITLE = "INTEL Engineered BENGALURU"
FPS = 30
AUDIO_RATE = 48000


def client_rect(title):
    user32 = ctypes.windll.user32
    hwnd = user32.FindWindowW(None, title)
    if not hwnd:
        return None
    rect = wintypes.RECT()
    if not user32.GetClientRect(hwnd, ctypes.byref(rect)):
        return None
    origin = wintypes.POINT(0, 0)
    user32.ClientToScreen(hwnd, ctypes.byref(origin))
    return hwnd, (origin.x, origin.y, rect.right - rect.left, rect.bottom - rect.top)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--driver", default="tools/tech_demo_driver.py")
    parser.add_argument("--seconds", type=float, default=78)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    args.out = args.out.resolve()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    if args.out.exists():
        args.out.unlink()
    temp_dir = Path(tempfile.mkdtemp(prefix="bengaluru-capture-"))
    raw_video = temp_dir / "video-only.mp4"
    audio_wav = temp_dir / "game-loopback.wav"
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    log_path = args.out.with_suffix(".log")
    log_handle = log_path.open("w", encoding="utf-8")
    game = subprocess.Popen([str(ROOT / "runtime/python.exe"), str(ROOT / args.driver)],
                            cwd=ROOT, stdout=log_handle, stderr=subprocess.STDOUT)
    audio_error = []
    audio_stop = threading.Event()
    audio_result = {"frames": 0, "peak": 0.0, "rms": 0.0}
    muted_sessions = []
    audio_file = wave.open(str(audio_wav), "wb")
    audio_file.setnchannels(2)
    audio_file.setsampwidth(2)
    audio_file.setframerate(AUDIO_RATE)

    def record_audio():
        try:
            speaker = sc.default_speaker()
            loopback = sc.get_microphone(id=str(speaker.name), include_loopback=True)
            with loopback.recorder(samplerate=AUDIO_RATE, channels=2, blocksize=4800) as recorder:
                while not audio_stop.is_set():
                    data = recorder.record(numframes=4800)
                    data = np.nan_to_num(data, nan=0.0, posinf=0.0, neginf=0.0)
                    audio_result["peak"] = max(audio_result["peak"], float(np.max(np.abs(data))))
                    audio_result["rms"] += float(np.mean(data * data)) * len(data)
                    audio_result["frames"] += len(data)
                    pcm = np.clip(data, -1.0, 1.0)
                    audio_file.writeframesraw((pcm * 32767.0).astype("<i2").tobytes())
        except BaseException as error:
            audio_error.append(f"{type(error).__name__}: {error}")

    try:
        deadline = time.perf_counter() + 30
        window = None
        while time.perf_counter() < deadline and game.poll() is None:
            window = client_rect(GAME_TITLE)
            if window and window[1][2] >= 320 and window[1][3] >= 240:
                break
            time.sleep(.2)
        if not window or game.poll() is not None:
            raise RuntimeError("Game window did not open for capture")
        hwnd, (left, top, width, height) = window
        ctypes.windll.user32.SetForegroundWindow(hwnd)
        if width % 2:
            width -= 1
        if height % 2:
            height -= 1
        for session in AudioUtilities.GetAllSessions():
            if session.ProcessId == game.pid or session.State != 1:
                continue
            simple = session.SimpleAudioVolume
            muted_sessions.append((simple, simple.GetMute(), simple.GetMasterVolume()))
            simple.SetMute(1, None)
        audio_thread = threading.Thread(target=record_audio, name="loopback", daemon=True)
        audio_thread.start()
        time.sleep(.35)
        command = [ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo",
                   "-pixel_format", "bgra", "-video_size", f"{width}x{height}",
                   "-framerate", str(FPS), "-i", "pipe:0", "-an", "-c:v", "h264_qsv",
                   "-preset", "1", "-global_quality", "25", "-pix_fmt", "yuv420p",
                   "-movflags", "+faststart", str(raw_video)]
        encoder = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL,
                                   stderr=subprocess.PIPE)
        count = 0
        started = time.perf_counter()
        next_frame = started
        with mss.MSS() as capture:
            monitor = {"left": left, "top": top, "width": width, "height": height}
            while count / FPS < args.seconds and game.poll() is None:
                wait = next_frame - time.perf_counter()
                if wait > 0:
                    time.sleep(wait)
                current = client_rect(GAME_TITLE)
                if current:
                    _, (x, y, w, h) = current
                    if (w, h) == (width, height):
                        monitor.update(left=x, top=y)
                # Hold real time at 30 fps. If a grab takes longer than one
                # frame interval the last frame repeats, so the video never
                # plays faster than the game did.
                target = int((time.perf_counter() - started) * FPS) + 1
                last = capture.grab(monitor).raw
                copies = min(3, max(1, target - count))
                for _ in range(copies):
                    encoder.stdin.write(last)
                    count += 1
                next_frame = started + count / FPS
        elapsed = time.perf_counter() - started
        encoder.stdin.close()
        encoder_error = encoder.stderr.read().decode("utf-8", errors="replace")
        code = encoder.wait(timeout=60)
        audio_stop.set()
        audio_thread.join(timeout=10)
        audio_file.close()
        for simple, was_muted, volume in muted_sessions:
            try:
                simple.SetMasterVolume(volume, None)
                simple.SetMute(was_muted, None)
            except Exception:
                pass
        muted_sessions.clear()
        if code != 0:
            raise RuntimeError("Video encoder failed: " + encoder_error)
        if audio_error:
            raise RuntimeError("System loopback capture failed: " + audio_error[0])
        if game.returncode != 0:
            raise RuntimeError(f"Driver exited {game.returncode}; see {log_path}")
        if audio_result["frames"] < AUDIO_RATE * max(1, elapsed * .90):
            raise RuntimeError("Loopback audio ended before the screen capture")
        if audio_result["rms"] / (audio_result["frames"] or 1) < 1e-8:
            raise RuntimeError("Captured loopback audio is silent")
        mux = [ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-i", str(raw_video),
               "-i", str(audio_wav), "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy",
               "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart",
               str(args.out)]
        subprocess.run(mux, check=True, capture_output=True, text=True)
        audio_result["rms"] = (audio_result["rms"] / max(1, audio_result["frames"])) ** .5
        print({"output": str(args.out), "driver": args.driver,
               "duration_s": round(elapsed, 2), "frames": count,
               "captured_fps": round(count / elapsed, 2), "resolution": [width, height],
               "audio": "default speaker WASAPI loopback",
               "audio_rms": round(audio_result["rms"], 5),
               "audio_peak": round(audio_result["peak"], 5),
               "bytes": args.out.stat().st_size, "game_exit": game.returncode,
               "log": str(log_path)}, flush=True)
    finally:
        audio_stop.set()
        for simple, was_muted, volume in muted_sessions:
            try:
                simple.SetMasterVolume(volume, None)
                simple.SetMute(was_muted, None)
            except Exception:
                pass
        if game.poll() is None:
            game.terminate()
        try:
            game.wait(timeout=8)
        except subprocess.TimeoutExpired:
            game.kill()
        log_handle.close()
        try:
            audio_file.close()
        except Exception:
            pass


if __name__ == "__main__":
    main()
