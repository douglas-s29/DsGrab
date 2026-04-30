import json
import os
import subprocess
import tempfile
import threading
import tkinter as tk
from pathlib import Path
from tkinter import messagebox

import keyboard
import pyperclip
from PIL import ImageGrab

APP_NAME = "DsGrab"
BASE_DIR = Path(__file__).resolve().parent
CONFIG_PATH = BASE_DIR / "config.json"
DEFAULT_HOTKEY = "f9"


class ConfigStore:
    def __init__(self, path: Path):
        self.path = path

    def load(self) -> dict:
        if not self.path.exists():
            return {"hotkey": DEFAULT_HOTKEY}
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            if "hotkey" not in data or not data["hotkey"]:
                data["hotkey"] = DEFAULT_HOTKEY
            return data
        except Exception:
            return {"hotkey": DEFAULT_HOTKEY}

    def save(self, data: dict) -> None:
        self.path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


class OcrEngine:
    """
    OCR sem instalação externa para o cliente final.

    Estratégia comercial:
    - O instalador do DsGrab deve incluir os binários do Tesseract em `runtime/tesseract/`.
    - Este app usa APENAS o binário embarcado; não depende de instalação global no PC.
    """

    def __init__(self, base_dir: Path):
        self.base_dir = base_dir
        self.tesseract_exe = self._detect_tesseract_exe()

    def _detect_tesseract_exe(self) -> Path:
        candidates = [
            self.base_dir / "runtime" / "tesseract" / "tesseract.exe",
            self.base_dir / "runtime" / "tesseract" / "bin" / "tesseract.exe",
        ]
        for exe in candidates:
            if exe.exists():
                return exe
        raise FileNotFoundError(
            "OCR runtime não encontrado. Empacote o Tesseract em runtime/tesseract/ dentro do instalador."
        )

    def image_to_text(self, image) -> str:
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            input_img = temp_path / "capture.png"
            output_base = temp_path / "result"

            image.save(input_img)

            cmd = [
                str(self.tesseract_exe),
                str(input_img),
                str(output_base),
                "-l",
                "por+eng",
                "--psm",
                "6",
            ]
            subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

            txt_file = output_base.with_suffix(".txt")
            if not txt_file.exists():
                return ""
            return txt_file.read_text(encoding="utf-8", errors="ignore").strip()


class CaptureOverlay:
    def __init__(self, root: tk.Tk, on_image_captured):
        self.root = root
        self.on_image_captured = on_image_captured
        self.start_x = 0
        self.start_y = 0
        self.rect_id = None
        self.overlay = None
        self.canvas = None

    def open(self):
        self.overlay = tk.Toplevel(self.root)
        self.overlay.attributes("-fullscreen", True)
        self.overlay.attributes("-alpha", 0.25)
        self.overlay.attributes("-topmost", True)
        self.overlay.configure(bg="black")
        self.overlay.overrideredirect(True)

        self.canvas = tk.Canvas(self.overlay, bg="black", highlightthickness=0, cursor="cross")
        self.canvas.pack(fill="both", expand=True)

        self.canvas.bind("<ButtonPress-1>", self._on_press)
        self.canvas.bind("<B1-Motion>", self._on_drag)
        self.canvas.bind("<ButtonRelease-1>", self._on_release)
        self.overlay.bind("<Escape>", lambda _: self._close())

    def _on_press(self, event):
        self.start_x = event.x_root
        self.start_y = event.y_root
        if self.rect_id:
            self.canvas.delete(self.rect_id)
        self.rect_id = self.canvas.create_rectangle(event.x, event.y, event.x, event.y, outline="#00BFFF", width=2)

    def _on_drag(self, event):
        self.canvas.coords(self.rect_id, self.start_x, self.start_y, event.x_root, event.y_root)

    def _on_release(self, event):
        x1, y1 = self.start_x, self.start_y
        x2, y2 = event.x_root, event.y_root
        left, right = sorted([x1, x2])
        top, bottom = sorted([y1, y2])

        self._close()

        if right - left < 4 or bottom - top < 4:
            return

        image = ImageGrab.grab(bbox=(left, top, right, bottom), all_screens=True)
        self.on_image_captured(image)

    def _close(self):
        if self.overlay is not None:
            self.overlay.destroy()
            self.overlay = None


class DsGrabApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title(APP_NAME)
        self.root.geometry("420x220")
        self.root.resizable(False, False)

        self.store = ConfigStore(CONFIG_PATH)
        self.config = self.store.load()
        self.hotkey = self.config.get("hotkey", DEFAULT_HOTKEY)
        self.hotkey_handler = None

        self.ocr = OcrEngine(BASE_DIR)
        self.status_var = tk.StringVar(value=f"Atalho atual: {self.hotkey.upper()}")

        self._build_ui()
        self._register_hotkey(self.hotkey)

    def _build_ui(self):
        frame = tk.Frame(self.root, padx=16, pady=16)
        frame.pack(fill="both", expand=True)

        tk.Label(frame, text="DsGrab", font=("Segoe UI", 16, "bold")).pack(anchor="w")
        tk.Label(frame, text="Capture texto da tela e copie automaticamente.").pack(anchor="w", pady=(0, 12))

        tk.Label(frame, textvariable=self.status_var, fg="#0B5394").pack(anchor="w", pady=(0, 8))
        tk.Label(frame, text="Modo comercial: OCR embarcado no instalador (sem instalação externa).", fg="#444").pack(
            anchor="w", pady=(0, 12)
        )

        tk.Button(frame, text="Alterar atalho", command=self._start_hotkey_capture).pack(anchor="w")
        tk.Button(frame, text="Minimizar", command=self.root.iconify).pack(anchor="w", pady=(8, 0))

    def _start_hotkey_capture(self):
        self.status_var.set("Pressione a nova tecla...")

        def capture_key():
            event = keyboard.read_event(suppress=False)
            while event.event_type != keyboard.KEY_DOWN:
                event = keyboard.read_event(suppress=False)

            new_hotkey = event.name
            self.root.after(0, lambda: self._apply_new_hotkey(new_hotkey))

        threading.Thread(target=capture_key, daemon=True).start()

    def _apply_new_hotkey(self, new_hotkey: str):
        if not new_hotkey:
            self.status_var.set(f"Atalho atual: {self.hotkey.upper()}")
            return

        try:
            if self.hotkey_handler is not None:
                keyboard.remove_hotkey(self.hotkey_handler)

            self.hotkey = new_hotkey.lower()
            self._register_hotkey(self.hotkey)
            self.config["hotkey"] = self.hotkey
            self.store.save(self.config)
            self.status_var.set(f"Atalho atual: {self.hotkey.upper()}")
        except Exception as exc:
            messagebox.showerror(APP_NAME, f"Não foi possível definir atalho: {exc}")
            self.status_var.set(f"Atalho atual: {self.hotkey.upper()}")

    def _register_hotkey(self, hotkey: str):
        self.hotkey_handler = keyboard.add_hotkey(hotkey, self._trigger_capture, suppress=False)

    def _trigger_capture(self):
        self.root.after(0, self._open_capture_overlay)

    def _open_capture_overlay(self):
        CaptureOverlay(self.root, self._process_image).open()

    def _process_image(self, image):
        try:
            text = self.ocr.image_to_text(image)
        except Exception as exc:
            self.status_var.set("Falha no OCR embarcado. Verifique o pacote de runtime.")
            messagebox.showerror(APP_NAME, f"Erro no OCR: {exc}")
            return

        if not text:
            self.status_var.set("Nenhum texto detectado na seleção.")
            return

        pyperclip.copy(text)
        self.status_var.set("Texto copiado! Use CTRL+V para colar.")


def main():
    if os.name != "nt":
        print("DsGrab foi pensado para Windows no modo instalador comercial.")
    root = tk.Tk()
    app = DsGrabApp(root)
    root.protocol("WM_DELETE_WINDOW", root.iconify)
    root.mainloop()


if __name__ == "__main__":
    main()
