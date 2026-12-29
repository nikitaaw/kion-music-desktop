# КИОН Музыка — десктоп-клиент для Linux и Windows

Неофициальный настольный клиент сервиса «КИОН Музыка» (музыкальный стриминг МТС,
веб-плеер `music.mts.ru`; адрес `music.kion.ru` ведёт туда же).

APK из Huawei AppGallery — Android-сборка, нативно в Linux и Windows она не работает,
поэтому сделаны **нативные клиенты-обёртки** вокруг официального веб-плеера:

| Платформа | Технология | Артефакт |
|---|---|---|
| Ubuntu / Linux Mint | Python 3 + GTK 3 + WebKit2GTK | `kion-music_1.0.2_all.deb` |
| Arch Linux / Arch Linux ARM | Python 3 + GTK 3 + WebKit2GTK (PKGBUILD) | `arch/kion-music-1.0.2-1-any.pkg.tar.zst` |
| Linux Mint (Flatpak) | org.gnome.Platform (WebKit2GTK) | `KionMusic-1.0.2-x86_64.flatpak` |
| Windows 10/11 x64 | Python + pywebview + Edge WebView2 | `KionMusic-1.0.2-win64.zip` |

## Возможности

- вход в аккаунт, воспроизведение, плейлисты — весь функционал веб-плеера;
- постоянный профиль: вход сохраняется между запусками
  (Linux: `~/.local/share/kion-music`, Windows: `%LOCALAPPDATA%\KionMusic`);
- окно авторизации: всплывающие окна (OAuth-вход, `target=_blank`) открываются
  отдельным окном приложения с общим профилем;
- загрузка треков: автоматически в «Загрузки» с уникальными именами и уведомлением
  (Linux и Windows);
- горячие клавиши: `F11` — полный экран, `Ctrl+R` / `F5` — обновить,
  `Alt+←` / `Alt+→` — назад/вперёд, `Alt+Home` — на главную,
  `Ctrl+Shift+O` — открыть в браузере, `Ctrl+Q` — выход;
- на Linux — панель управления (назад/вперёд/обновить/главная/меню), ярлык в меню,
  поддержка `mailto:`/внешних схем, обход чёрного экрана на NVIDIA;
- на Windows — окно без лишнего хрома, контекстное меню и ускорители WebView2 отключены.

## Установка

### Linux (Ubuntu 22.04/24.04, Linux Mint 21/22) — .deb

```bash
sudo apt install ./linux/kion-music_1.0.2_all.deb
```

Зависимости подтягиваются автоматически: `python3-gi`, `gir1.2-gtk-3.0`,
`gir1.2-webkit2-4.1` (Ubuntu 24.04 / Mint 22) или `gir1.2-webkit2-4.0`
(Ubuntu 22.04 / Mint 21). Запуск — из меню приложений или `kion-music`.

### Arch Linux / Arch Linux ARM — пакет или PKGBUILD

Готовый пакет:

```bash
sudo pacman -U arch/kion-music-1.0.2-1-any.pkg.tar.zst
```

Или сборка из `PKGBUILD`:

```bash
cd arch && makepkg -si
```

Зависимости: `python`, `python-gobject`, `gtk3`, `webkit2gtk-4.1`.

### Что исправлено в 1.0.2 (Linux)

- **Окно авторизации**: разрешены всплывающие окна
  (`javascript-can-open-windows-automatically`), окно входа показывается
  после `ready-to-show` и привязано к приложению.
- **Загрузки треков**: реализован `decide-destination` — файлы сохраняются в
  «Загрузки» (`$XDG_DOWNLOAD_DIR` или `~/Downloads`) с уникальными именами и
  уведомлением о завершении.
- Включён `enable-encrypted-media`, исправлена горячая клавиша `F5`.
- Добавлена сборка для Arch Linux (`arch/PKGBUILD`).

### Linux Mint — Flatpak

Нужен Flatpak (на Mint он обычно уже установлен; для установки: `sudo apt install flatpak`
и при необходимости `flatpak remote-add --if-not-exists flathub https://flathub.org/repo/flathub.flatpakrepo`,
затем перезаход в сессию).

```bash
flatpak install --user ./KionMusic-1.0.2-x86_64.flatpak
flatpak run io.github.nikitaaw.KionMusic
```

Приложение и ярлык «КИОН Музыка» появятся в меню. Runtime `org.gnome.Platform//51`
(в нём уже есть Python/PyGObject и WebKit2GTK) Flatpak докачает сам.
Профиль и вход хранятся внутри песочницы (`~/.var/app/io.github.nikitaaw.KionMusic`).

### Windows 10/11 x64

1. Скачайте `KionMusic-1.0.2-win64.zip` из раздела **Releases** и распакуйте.
2. Запустите `KionMusic.exe`.
3. Нужен Microsoft Edge WebView2 Runtime (в Windows 11 уже есть, в Windows 10
   ставится вместе с Microsoft Edge; при отсутствии — [Evergreen Runtime](https://developer.microsoft.com/microsoft-edge/webview2/)).
4. Файл не подписан сертификатом, поэтому SmartScreen может показать предупреждение:
   «Подробнее» → «Выполнить в любом случае».

### Что исправлено в 1.0.2 (Windows)

- **Окно авторизации**: всплывающие окна WebView2 (`NewWindowRequested`) больше не
  подменяют основное окно — открывается отдельное окно приложения с тем же
  профилем (общие cookies); в нём работают горячие клавиши.
- **Загрузки треков**: автосохранение в «Загрузки» (`Downloads`) через
  `DownloadStarting` с уникальными именами (`файл (1).mp3`), без диалога,
  с уведомлением о завершении/ошибке (WinForms NotifyIcon).
- Версия 1.0.2 в приложении и ресурсах exe (FileVersion/ProductVersion),
  обновлён portable zip.

## Переменные окружения

| Переменная | Назначение |
|---|---|
| `KION_URL` | стартовый адрес (по умолчанию `https://music.mts.ru/`) |
| `KION_UA` | свой User-Agent |
| `KION_DEBUG=1` | режим отладки: на Linux — инспектор WebKit, на Windows — DevTools WebView2 |
| `WEBKIT_DISABLE_DMABUF_RENDERER=1` | Linux: программный рендеринг (на NVIDIA выставляется автоматически) |

## Сборка

### Linux

```bash
cd linux
./build.sh                # нужен dpkg-deb
# или на Windows (без dpkg): powershell -ExecutionPolicy Bypass -File build.ps1
```

### Windows

```powershell
cd windows
powershell -ExecutionPolicy Bypass -File build.ps1
```

Скрипт берёт версию из `APP_VERSION` в `app.py`, создаёт `.venv`, ставит
`pywebview` + `pyinstaller` и собирает `dist\KionMusic.exe` и
`dist\KionMusic-1.0.2-win64.zip`.

### Flatpak (Linux)

```bash
flatpak-builder --force-clean --disable-rofiles-fuse --repo=repo build-dir io.github.nikitaaw.KionMusic.yml
flatpak build-bundle repo KionMusic-1.0.2-x86_64.flatpak io.github.nikitaaw.KionMusic
```

Манифест `io.github.nikitaaw.KionMusic.yml` лежит в корне репозитория и использует
те же исходники, что и .deb (`linux/pkg/`).

## Структура репозитория

```
io.github.nikitaaw.KionMusic.yml  манифест Flatpak (org.gnome.Platform 51)
linux/    .deb-пакет: pkg/ (DEBIAN + /usr), build.sh, build.ps1, README.md
arch/     PKGBUILD и готовый пакет для Arch Linux / Arch Linux ARM
windows/  app.py (pywebview), build.ps1, assets/kion-music.ico
.github/workflows/build.yml  CI: .deb, Windows zip и Flatpak (по тегам v* — релиз)
```

## Правовая оговорка

Проект не связан с ПАО «МТС» и не содержит кода или контента сервиса.
Товарные знаки «КИОН», «МТС», иконка и контент принадлежат их правообладателям.
Для работы требуется действующая подписка/аккаунт сервиса.
