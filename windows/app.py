#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""КИОН Музыка — неофициальный настольный клиент для Windows.

Обёртка (pywebview + Microsoft Edge WebView2) вокруг веб-плеера music.mts.ru:
вход в аккаунт, прослушивание музыки, загрузка треков, полноэкранный режим.
"""

import os
import sys
import webbrowser

APP_NAME = "КИОН Музыка"
APP_VERSION = "1.0.0"
DEFAULT_URL = "https://music.mts.ru/"


def fatal(message):
    # В оконном (без консоли) режиме показываем системное сообщение
    try:
        import tkinter
        from tkinter import messagebox
        root = tkinter.Tk()
        root.withdraw()
        messagebox.showerror(APP_NAME, message)
        root.destroy()
    except Exception:
        pass
    try:
        sys.stderr.write(message + "\n")
    except Exception:
        pass
    sys.exit(1)


try:
    import webview
except ImportError as exc:
    fatal("Не найден pywebview: %s\nУстановите: pip install pywebview" % exc)


# ────── Горячие клавиши внутри страницы ──────
# WebView2-ускорители в pywebview отключены, поэтому вешаем свой обработчик
# и вызываем Python-API через мост window.pywebview.api.

KEY_SCRIPT = r"""
(function () {
  if (window.__kionMusicKeys) { return; }
  window.__kionMusicKeys = true;
  document.addEventListener('keydown', function (event) {
    var api = window.pywebview && window.pywebview.api;
    if (!api || typeof api.action !== 'function') { return; }
    var key = event.key;
    var k = (key || '').toLowerCase();
    if (key === 'F11') {
      event.preventDefault();
      api.action('fullscreen');
    } else if (key === 'F5' || (event.ctrlKey && !event.shiftKey && !event.altKey && k === 'r')) {
      event.preventDefault();
      api.action('reload');
    } else if (event.altKey && key === 'ArrowLeft') {
      event.preventDefault();
      api.action('back');
    } else if (event.altKey && key === 'ArrowRight') {
      event.preventDefault();
      api.action('forward');
    } else if (event.altKey && key === 'Home') {
      event.preventDefault();
      api.action('home');
    } else if (event.ctrlKey && event.shiftKey && k === 'o') {
      event.preventDefault();
      api.action('browser');
    } else if (event.ctrlKey && !event.shiftKey && !event.altKey && k === 'q') {
      event.preventDefault();
      api.action('quit');
    }
  }, true);
})();
"""


class Api:
    """Методы, доступные из страницы как window.pywebview.api.*"""

    def __init__(self):
        self.window = None
        self.home_url = DEFAULT_URL

    def action(self, name):
        win = self.window
        if win is None:
            return False
        try:
            if name == "fullscreen":
                win.toggle_fullscreen()
            elif name == "reload":
                win.run_js("location.reload()")
            elif name == "back":
                win.run_js("history.back()")
            elif name == "forward":
                win.run_js("history.forward()")
            elif name == "home":
                win.load_url(self.home_url)
            elif name == "browser":
                webbrowser.open(win.get_current_url() or self.home_url)
            elif name == "quit":
                win.destroy()
            else:
                return False
            return True
        except Exception:
            return False


def resolve_url():
    url = os.environ.get("KION_URL", DEFAULT_URL)
    for arg in sys.argv[1:]:
        if arg.startswith(("http://", "https://")):
            url = arg
            break
    return url


def storage_directory():
    base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
    path = os.path.join(base, "KionMusic")
    try:
        os.makedirs(path, exist_ok=True)
        return path
    except OSError:
        return None


def main():
    url = resolve_url()
    api = Api()
    api.home_url = url

    window = webview.create_window(
        APP_NAME,
        url,
        js_api=api,
        width=1280,
        height=840,
        min_size=(420, 560),
        background_color="#0a0a0f",
        text_select=True,
    )
    api.window = window

    # Настройки pywebview — до запуска цикла
    webview.settings["ALLOW_DOWNLOADS"] = True            # диалог сохранения файла
    webview.settings["OPEN_EXTERNAL_LINKS_IN_BROWSER"] = False  # OAuth-попапы в этом же окне

    def on_loaded():
        try:
            window.run_js(KEY_SCRIPT)
        except Exception:
            pass

    window.events.loaded += on_loaded

    debug = bool(os.environ.get("KION_DEBUG"))
    user_agent = os.environ.get("KION_UA") or None

    try:
        webview.start(
            gui="edgechromium",
            debug=debug,
            private_mode=False,
            storage_path=storage_directory(),
            user_agent=user_agent,
        )
    except Exception as exc:
        fatal(
            "Не удалось запустить Microsoft Edge WebView2: %s\n\n"
            "Установите WebView2 Runtime:\n"
            "https://developer.microsoft.com/microsoft-edge/webview2/" % exc
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
