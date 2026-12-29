#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""КИОН Музыка — неофициальный настольный клиент для Linux.

Тонкая нативная обёртка (GTK 3 + WebKit2GTK) вокруг веб-плеера music.mts.ru:
вход в аккаунт, прослушивание музыки, загрузка треков, полноэкранный режим.
"""

import html
import os
import sys
import urllib.parse

APP_ID = "io.github.nikitaaw.KionMusic"
APP_NAME = "КИОН Музыка"
APP_VERSION = "1.0.2"
DEFAULT_URL = "https://music.mts.ru/"
DATA_SUBDIR = "kion-music"
DOWNLOAD_URL = "https://music.mts.ru/"


def _fatal(message):
    sys.stderr.write(message + "\n")
    sys.exit(1)


# ────── Проверка зависимостей PyGObject / GTK / WebKit ──────

try:
    import gi
    gi.require_version("Gtk", "3.0")
    gi.require_version("Gdk", "3.0")
except (ImportError, ValueError) as exc:
    _fatal(
        "Не найдены PyGObject/GTK 3: %s\n"
        "Установите: sudo apt install python3-gi gir1.2-gtk-3.0" % exc
    )

_webkit_version = None
for _ver in ("4.1", "4.0"):
    try:
        gi.require_version("WebKit2", _ver)
        _webkit_version = _ver
        break
    except ValueError:
        continue
if _webkit_version is None:
    _fatal(
        "Не найден WebKit2GTK (gir1.2-webkit2-4.1 или gir1.2-webkit2-4.0).\n"
        "Установите: sudo apt install gir1.2-webkit2-4.1"
    )

from gi.repository import Gdk, Gio, GLib, Gtk, WebKit2


# ────── Адрес запуска ──────

def resolve_home_url():
    url = os.environ.get("KION_URL", DEFAULT_URL)
    if len(sys.argv) > 1 and sys.argv[1].startswith(("http://", "https://")):
        url = sys.argv[1]
    return url


# ────── Настройки WebView ──────

def _env_flag(name, default=True):
    # Переключатели для замеров производительности: KION_<NAME>=0 выключает
    value = os.environ.get(name)
    if value is None or value == "":
        return default
    return value.strip().lower() not in ("0", "false", "no", "off")


def apply_settings(settings):
    props = {
        "enable-javascript": True,
        "enable-media": True,
        "enable-webaudio": True,
        "enable-webgl": _env_flag("KION_WEBGL"),
        "enable-smooth-scrolling": _env_flag("KION_SMOOTH_SCROLL"),
        "enable-page-cache": True,
        "enable-back-forward-navigation-gestures": True,
        "javascript-can-open-windows-automatically": True,
        "enable-encrypted-media": True,
        "media-playback-requires-user-gesture": False,
        "enable-developer-extras": bool(os.environ.get("KION_DEBUG")),
    }
    for key, value in props.items():
        try:
            settings.set_property(key, value)
        except (TypeError, ValueError):
            pass
    # Пользовательский User-Agent (если сервис перестанет пускать WebKit)
    user_agent = os.environ.get("KION_UA")
    if user_agent:
        try:
            settings.set_property("user-agent", user_agent)
        except (TypeError, ValueError):
            pass
    return settings


def make_settings():
    settings = WebKit2.Settings()
    return apply_settings(settings)


# ────── Постоянный профиль (cookies, кэш) ──────

def make_context():
    data_dir = os.path.join(GLib.get_user_data_dir(), DATA_SUBDIR)
    cache_dir = os.path.join(GLib.get_user_cache_dir(), DATA_SUBDIR)
    paths = (
        os.path.join(data_dir, "data"),
        os.path.join(cache_dir, "cache"),
        os.path.join(cache_dir, "http"),
    )
    for path in paths:
        try:
            os.makedirs(path, exist_ok=True)
        except OSError:
            pass
    try:
        manager = WebKit2.WebsiteDataManager(
            base_data_directory=paths[0],
            base_cache_directory=paths[1],
            base_http_cache_directory=paths[2],
        )
        return WebKit2.WebContext(website_data_manager=manager)
    except Exception:
        pass
    try:
        # Резервный вариант: профиль WebKit по умолчанию
        return WebKit2.WebContext()
    except Exception:
        return None


# ────── Страница ошибки загрузки ──────

ERROR_HTML = """<!doctype html>
<html lang="ru"><head><meta charset="utf-8"><title>Нет соединения</title>
<style>
html, body {{ height: 100%; margin: 0; }}
body {{ display: flex; align-items: center; justify-content: center;
  background: #0b0b10; color: #e8edf0;
  font-family: 'Segoe UI', Roboto, Arial, sans-serif; }}
.box {{ max-width: 520px; padding: 32px; text-align: center; }}
h1 {{ font-size: 22px; font-weight: 600; margin: 0 0 12px; }}
p {{ color: #8b949e; line-height: 1.5; margin: 0 0 28px; word-break: break-all; }}
a {{ display: inline-block; padding: 10px 22px; border-radius: 999px;
  background: #7b3ff2; color: #ffffff; text-decoration: none; font-weight: 600; }}
</style></head><body><div class="box">
<h1>Не удалось загрузить страницу</h1>
<p>{detail}</p>
<a href="{url}">Повторить</a>
</div></body></html>"""


# ────── Главное окно ──────

class MainWindow(Gtk.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app)
        self.home_url = resolve_home_url()
        self.context = make_context()

        self.set_title(APP_NAME)
        self.set_default_size(1280, 840)
        self.set_size_request(400, 560)
        self.set_icon_name(APP_ID)
        self.set_position(Gtk.WindowPosition.CENTER)

        # Загрузки сайта — в папку «Загрузки» с уведомлением по завершении
        if self.context is not None:
            try:
                self.context.connect("download-started", self._on_download_started)
            except TypeError:
                pass

        self.view = self._create_view()
        try:
            self.view.set_background_color(
                Gdk.RGBA(red=0.04, green=0.04, blue=0.06, alpha=1.0)
            )
        except Exception:
            pass

        self.header = self._build_header()
        self.set_titlebar(self.header)
        self.add(self.view)

        self._wire_view(self.view, self)

        # Состояние кнопок «Назад/Вперёд»
        self.view.connect("notify::uri", self._update_nav_state)
        self.view.connect("load-changed", self._update_nav_state)
        self._update_nav_state()

        self.connect("window-state-event", self._on_window_state)
        self.view.load_uri(self.home_url)

    # ────── Создание WebView ──────

    def _create_view(self):
        if self.context is not None:
            try:
                return WebKit2.WebView(
                    web_context=self.context,
                    settings=make_settings(),
                )
            except Exception:
                pass
        view = WebKit2.WebView()
        try:
            apply_settings(view.get_settings())
        except Exception:
            pass
        return view

    def _wire_view(self, view, window):
        view.connect("decide-policy", self._on_decide_policy)
        view.connect("create", self._on_create)
        view.connect("load-failed", self._on_load_failed)
        view.connect(
            "notify::title",
            lambda v, p, w=window: self._on_title_changed(v, w),
        )
        try:
            view.connect("permission-request", self._on_permission_request)
        except TypeError:
            pass
        try:
            view.connect("enter-fullscreen", self._on_enter_fullscreen)
            view.connect("leave-fullscreen", self._on_leave_fullscreen)
        except TypeError:
            pass

    # ────── Панель управления ──────

    def _tool_button(self, icon_name, tooltip, action):
        button = Gtk.Button.new_from_icon_name(icon_name, Gtk.IconSize.LARGE_TOOLBAR)
        button.set_tooltip_text(tooltip)
        button.set_action_name(action)
        button.set_can_focus(False)
        try:
            button.get_style_context().add_class("flat")
        except Exception:
            pass
        return button

    def _build_header(self):
        bar = Gtk.HeaderBar()
        bar.set_show_close_button(True)
        bar.set_title(APP_NAME)

        self.btn_back = self._tool_button("go-previous-symbolic", "Назад (Alt+←)", "app.back")
        self.btn_forward = self._tool_button("go-next-symbolic", "Вперёд (Alt+→)", "app.forward")
        self.btn_reload = self._tool_button("view-refresh-symbolic", "Обновить (Ctrl+R)", "app.reload")
        self.btn_home = self._tool_button("go-home-symbolic", "На главную", "app.home")
        for button in (self.btn_back, self.btn_forward, self.btn_reload, self.btn_home):
            bar.pack_start(button)

        menu = Gio.Menu()
        menu.append("Назад", "app.back")
        menu.append("Вперёд", "app.forward")
        menu.append("Обновить", "app.reload")
        menu.append("Открыть в браузере", "app.browser")
        menu.append("Во весь экран", "app.fullscreen")
        menu.append("О программе", "app.about")
        menu.append("Выход", "app.quit")

        menu_button = Gtk.MenuButton()
        menu_button.set_image(
            Gtk.Image.new_from_icon_name("open-menu-symbolic", Gtk.IconSize.LARGE_TOOLBAR)
        )
        menu_button.set_tooltip_text("Меню")
        menu_button.set_can_focus(False)
        popover = Gtk.Popover.new_from_model(menu_button, menu)
        menu_button.set_popover(popover)
        bar.pack_end(menu_button)
        return bar

    def _update_nav_state(self, *_args):
        try:
            self.btn_back.set_sensitive(self.view.can_go_back())
            self.btn_forward.set_sensitive(self.view.can_go_forward())
        except Exception:
            pass

    # ────── Обработчики WebView ──────

    def _on_title_changed(self, view, window):
        title = view.get_title()
        if title:
            window.set_title(title)

    def _on_decide_policy(self, view, decision, decision_type):
        if decision_type not in (
            WebKit2.PolicyDecisionType.NAVIGATION_ACTION,
            WebKit2.PolicyDecisionType.NEW_WINDOW_ACTION,
        ):
            return False
        action = decision.get_navigation_action()
        uri = action.get_request().get_uri() or ""
        scheme = urllib.parse.urlparse(uri).scheme.lower()
        # Внешние схемы (mailto:, tg:, magnet: и т.п.) — в системное приложение
        if scheme and scheme not in ("http", "https", "about", "data", "blob", "javascript"):
            try:
                Gio.AppInfo.launch_default_for_uri(uri, None)
            except GLib.Error:
                pass
            decision.ignore()
            return True
        return False

    def _on_create(self, view, action):
        # Всплывающие окна (OAuth-вход, target=_blank) — отдельное окно
        # с общим контекстом и профилем
        child = WebKit2.WebView.new_with_related_view(view)
        app = self.get_application()
        popup = Gtk.Window(application=app) if app is not None else Gtk.Window()
        popup.set_transient_for(self)
        popup.set_title(APP_NAME)
        popup.set_default_size(1000, 720)
        popup.set_icon_name(APP_ID)
        popup.add(child)
        self._wire_view(child, popup)
        if not hasattr(self, "_popups"):
            self._popups = set()
        self._popups.add(popup)
        popup.connect("destroy", lambda *_: self._popups.discard(popup))

        shown = {"done": False}

        def show_popup(*_args):
            if shown["done"]:
                return
            shown["done"] = True
            try:
                popup.show_all()
                popup.present()
            except Exception:
                pass

        # WebKit рекомендует показывать новое окно только после ready-to-show
        child.connect("ready-to-show", show_popup)
        # Страховка, если страница не успела отрисоваться
        GLib.timeout_add(500, lambda: (show_popup(), False)[1])
        return child

    def _on_load_failed(self, view, load_event, failing_uri, error):
        try:
            if error.matches(Gio.io_error_quark(), Gio.IOErrorEnum.CANCELLED):
                return False
        except Exception:
            pass
        target = failing_uri or self.home_url
        page = ERROR_HTML.format(
            url=html.escape(target, quote=True),
            detail=html.escape(error.message or "Неизвестная ошибка"),
        )
        try:
            view.load_html(page, target)
        except Exception:
            pass
        return True

    def _on_permission_request(self, view, request):
        # Разрешаем уведомления и DRM (если поддерживается), остальное запрещаем
        try:
            if isinstance(request, WebKit2.NotificationPermissionRequest):
                request.allow()
                return True
        except Exception:
            pass
        try:
            media_key_cls = getattr(WebKit2, "MediaKeySystemPermissionRequest", None)
            if media_key_cls is not None and isinstance(request, media_key_cls):
                request.allow()
                return True
        except Exception:
            pass
        try:
            request.deny()
        except Exception:
            pass
        return True

    # ────── Полноэкранный режим ──────

    def _on_enter_fullscreen(self, view):
        self.fullscreen()
        return True

    def _on_leave_fullscreen(self, view):
        self.unfullscreen()
        return True

    def _on_window_state(self, window, event):
        try:
            fullscreen = bool(event.new_window_state & Gdk.WindowState.FULLSCREEN)
        except Exception:
            return False
        if fullscreen:
            self.header.hide()
        else:
            self.header.show()
        return False

    # ────── Загрузки ──────

    def _downloads_dir(self):
        path = GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_DOWNLOAD)
        if not path:
            path = os.path.join(os.path.expanduser("~"), "Downloads")
        try:
            os.makedirs(path, exist_ok=True)
        except OSError:
            pass
        return path

    @staticmethod
    def _unique_filename(directory, filename):
        filename = os.path.basename((filename or "").strip()) or "download"
        base, ext = os.path.splitext(filename)
        candidate = os.path.join(directory, filename)
        index = 1
        while os.path.exists(candidate):
            candidate = os.path.join(directory, "%s (%d)%s" % (base, index, ext))
            index += 1
        return candidate

    def _on_download_started(self, context, download):
        state = {"path": None, "name": "файл"}

        def on_decide_destination(dl, suggested_filename):
            try:
                path = self._unique_filename(
                    self._downloads_dir(), suggested_filename or "download"
                )
                state["path"] = path
                state["name"] = os.path.basename(path)
                dl.set_destination(GLib.filename_to_uri(path, None))
                return True
            except Exception:
                return False

        def name_of(dl):
            if state["path"]:
                return state["name"]
            try:
                destination = dl.get_destination()
                if destination:
                    return os.path.basename(GLib.filename_from_uri(destination)[0])
            except Exception:
                pass
            return state["name"]

        def on_finished(dl):
            self._notify(
                "Загрузка завершена",
                "%s — сохранено в «Загрузки»" % name_of(dl),
            )

        def on_failed(dl, error):
            message = getattr(error, "message", None) or str(error)
            self._notify("Ошибка загрузки", "%s: %s" % (name_of(dl), message))

        download.connect("decide-destination", on_decide_destination)
        download.connect("finished", on_finished)
        download.connect("failed", on_failed)

    def _notify(self, title, body):
        try:
            app = self.get_application()
            if app is None:
                return
            notification = Gio.Notification.new(title)
            notification.set_body(body or "")
            app.send_notification(None, notification)
        except Exception:
            pass


# ────── Приложение и действия меню ──────

class KionMusicApp(Gtk.Application):
    def __init__(self):
        super().__init__(application_id=APP_ID, flags=Gio.ApplicationFlags(0))
        self.window = None

    def do_startup(self):
        Gtk.Application.do_startup(self)

        gtk_settings = Gtk.Settings.get_default()
        if gtk_settings is not None:
            try:
                gtk_settings.set_property("gtk-application-prefer-dark-theme", True)
            except Exception:
                pass

        definitions = (
            ("home", self._act_home, ["<Alt>Home"]),
            ("back", self._act_back, ["<Alt>Left"]),
            ("forward", self._act_forward, ["<Alt>Right"]),
            ("reload", self._act_reload, ["<Control>r", "F5"]),
            ("browser", self._act_browser, ["<Control><Shift>o"]),
            ("fullscreen", self._act_fullscreen, ["F11"]),
            ("about", self._act_about, []),
            ("quit", self._act_quit, ["<Control>q"]),
        )
        for name, handler, accels in definitions:
            action = Gio.SimpleAction.new(name, None)
            action.connect("activate", handler)
            self.add_action(action)
            if accels:
                self.set_accels_for_action("app." + name, accels)

    def do_activate(self):
        if self.window is None:
            self.window = MainWindow(self)
        self.window.present()

    def _act_home(self, *_args):
        if self.window is not None:
            self.window.view.load_uri(self.window.home_url)

    def _act_back(self, *_args):
        if self.window is not None:
            self.window.view.go_back()

    def _act_forward(self, *_args):
        if self.window is not None:
            self.window.view.go_forward()

    def _act_reload(self, *_args):
        if self.window is not None:
            self.window.view.reload()

    def _act_browser(self, *_args):
        if self.window is None:
            return
        uri = self.window.view.get_uri() or self.window.home_url
        try:
            Gio.AppInfo.launch_default_for_uri(uri, None)
        except GLib.Error:
            pass

    def _act_fullscreen(self, *_args):
        if self.window is None:
            return
        try:
            gdk_window = self.window.get_window()
            if gdk_window is not None and (gdk_window.get_state() & Gdk.WindowState.FULLSCREEN):
                self.window.unfullscreen()
            else:
                self.window.fullscreen()
        except Exception:
            pass

    def _act_about(self, *_args):
        dialog = Gtk.AboutDialog(transient_for=self.window, modal=True)
        dialog.set_program_name(APP_NAME)
        dialog.set_version(APP_VERSION)
        dialog.set_comments(
            "Неофициальный настольный клиент КИОН Музыка (веб-обёртка GTK 3 + WebKit2GTK).\n"
            "Сервис: music.mts.ru. Товарные знаки и контент принадлежат их правообладателям."
        )
        dialog.set_logo_icon_name(APP_ID)
        dialog.set_website("https://music.mts.ru/")
        dialog.set_website_label("music.mts.ru")
        dialog.connect("response", lambda d, _r: d.destroy())
        dialog.present()

    def _act_quit(self, *_args):
        self.quit()


# ────── Точка входа ──────

def main():
    GLib.set_prgname("kion-music")
    GLib.set_application_name(APP_NAME)
    try:
        Gdk.set_program_class("KionMusic")
    except Exception:
        pass
    app = KionMusicApp()
    return app.run([sys.argv[0]])


if __name__ == "__main__":
    sys.exit(main())
