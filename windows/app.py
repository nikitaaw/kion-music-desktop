#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""КИОН Музыка — неофициальный настольный клиент для Windows (1.0.2).

Обёртка (pywebview + Microsoft Edge WebView2) вокруг веб-плеера music.mts.ru:
вход в аккаунт (отдельное окно авторизации), прослушивание музыки,
загрузка треков в «Загрузки» с уникальными именами, полноэкранный режим.
"""

import os
import sys
import threading
import time
import webbrowser

APP_NAME = "КИОН Музыка"
APP_VERSION = "1.0.2"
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
        # Поля с подчёркиванием: pywebview не обходит их при экспорте JS-API
        # (иначе рекурсивно обходится всё дерево window.native и COM-объектов)
        self._window = None
        self._home_url = DEFAULT_URL

    def _attach(self, window, home_url):
        self._window = window
        self._home_url = home_url

    def action(self, name):
        win = self._window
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
                win.load_url(self._home_url)
            elif name == "browser":
                webbrowser.open(win.get_current_url() or self._home_url)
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


# ────── Загрузки: «Загрузки» + уникальные имена + уведомление ──────

def downloads_directory():
    path = None
    try:
        import winreg
        subkey = r"Software\Microsoft\Windows\CurrentVersion\Explorer\Shell Folders"
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, subkey) as key:
            value, _ = winreg.QueryValueEx(key, "{374DE290-123F-4565-9164-39C4925E467B}")
            path = os.path.expandvars(value)
    except Exception:
        path = None
    if not path:
        path = os.path.join(os.path.expanduser("~"), "Downloads")
    try:
        os.makedirs(path, exist_ok=True)
    except OSError:
        pass
    return path


def unique_filename(directory, filename):
    filename = os.path.basename((filename or "").strip()) or "download"
    base, ext = os.path.splitext(filename)
    candidate = os.path.join(directory, filename)
    index = 1
    while os.path.exists(candidate):
        candidate = os.path.join(directory, "%s (%d)%s" % (base, index, ext))
        index += 1
    return candidate


_notify_icon = None


def notify(title, body):
    # Всплывающее уведомление через NotifyIcon (WinForms уже загружен pywebview)
    global _notify_icon
    try:
        import clr
        clr.AddReference("System.Windows.Forms")
        clr.AddReference("System.Drawing")
        from System.Drawing import SystemIcons
        from System.Windows.Forms import NotifyIcon, ToolTipIcon
        if _notify_icon is None:
            icon = NotifyIcon()
            icon.Icon = SystemIcons.Information
            icon.Text = APP_NAME[:63]
            icon.Visible = True
            _notify_icon = icon
        _notify_icon.ShowBalloonTip(4000, title, body, ToolTipIcon.Info)
    except Exception:
        pass


def wire_window(win):
    def on_loaded():
        try:
            win.run_js(KEY_SCRIPT)
        except Exception:
            pass

    try:
        win.events.loaded += on_loaded
    except Exception:
        pass


def main():
    url = resolve_url()
    api = Api()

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
    api._attach(window, url)

    # Настройки pywebview — до запуска цикла
    webview.settings["ALLOW_DOWNLOADS"] = True            # запасной вариант — диалог сохранения
    webview.settings["OPEN_EXTERNAL_LINKS_IN_BROWSER"] = False  # запасной вариант — в этом же окне

    wire_window(window)

    # ────── Всплывающие окна (OAuth-вход, target=_blank) ──────
    # Как в Linux-версии 1.0.2: отдельное окно приложения с тем же профилем
    # (общие cookies), чтобы вход в аккаунт не подменял основное окно.

    def open_popup(uri):
        if not uri:
            return
        try:
            popup_api = Api()
            popup = webview.create_window(
                APP_NAME,
                uri,
                js_api=popup_api,
                width=1000,
                height=720,
                min_size=(420, 520),
                background_color="#0a0a0f",
                text_select=True,
            )
            popup_api._attach(popup, url)
            wire_window(popup)
        except Exception:
            pass

    # ────── Тонкая настройка WebView2 до его инициализации ──────
    # pywebview подписывается на события WebView2 в on_webview_ready; подменяем
    # обработчики на уровне экземпляра EdgeChrome до этого момента. Если не
    # успели — остаются штатные обработчики pywebview (диалог сохранения и
    # открытие ссылки в этом же окне), приложение продолжает работать.

    def install_hooks():
        native = None
        gui = None
        for _ in range(300):
            native = getattr(window, "native", None)
            gui = getattr(native, "browser", None) if native is not None else None
            if gui is not None and getattr(gui, "webview", None) is not None:
                break
            time.sleep(0.01)
        if gui is None or getattr(gui, "webview", None) is None:
            return

        def on_download_starting(sender, args):
            try:
                suggested = os.path.basename(str(args.ResultFilePath) or "") or "download"
                target = unique_filename(downloads_directory(), suggested)
                args.ResultFilePath = target
                args.Handled = True
                operation = args.DownloadOperation
                name = os.path.basename(target)
                state = {"done": False}

                def on_state_changed(op, _event_args):
                    if state["done"]:
                        return
                    try:
                        status = op.State.ToString()
                    except Exception:
                        status = str(op.State)
                    if status == "Completed":
                        state["done"] = True
                        notify("Загрузка завершена", "%s — сохранено в «Загрузки»" % name)
                    elif status == "Interrupted":
                        state["done"] = True
                        try:
                            reason = op.InterruptReason.ToString()
                        except Exception:
                            reason = ""
                        notify("Ошибка загрузки", "%s: %s" % (name, reason))

                operation.StateChanged += on_state_changed
            except Exception:
                pass

        gui.on_download_starting = on_download_starting

        def on_new_window_request(sender, args):
            try:
                uri = str(args.Uri)
                args.Handled = True
            except Exception:
                return
            threading.Thread(target=open_popup, args=(uri,), daemon=True).start()

        gui.on_new_window_request = on_new_window_request

    threading.Thread(target=install_hooks, daemon=True).start()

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
