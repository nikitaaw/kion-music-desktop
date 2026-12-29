# КИОН Музыка — .deb для Ubuntu / Linux Mint

Неофициальный настольный клиент «КИОН Музыка» (музыкальный стриминг МТС,
веб-плеер `music.mts.ru`, ссылка `music.kion.ru` ведёт туда же).

## Что это

APK из Huawei AppGallery — Android-сборка, нативно в Ubuntu она не работает.
Вместо перепаковки APK сделан **нативный клиент-обёртка** на GTK 3 + WebKit2GTK:
он открывает официальный веб-плеер в отдельном окне и добавляет нативную
интеграцию с рабочим столом.

Возможности:
- вход в аккаунт, воспроизведение, плейлисты — весь функционал веб-плеера;
- постоянный профиль (cookies/кэш в `~/.local/share/kion-music` и `~/.cache/kion-music`) — вход сохраняется;
- панель управления: назад / вперёд / обновить / на главную / меню;
- горячие клавиши: `Ctrl+R` / `F5` — обновить, `Alt+←` / `Alt+→` — навигация,
  `Alt+Home` — на главную, `Ctrl+Shift+O` — открыть в браузере, `F11` — полный экран, `Ctrl+Q` — выход;
- всплывающие окна (OAuth-вход) — в отдельном окне с общим профилем;
- загрузка треков — в папку «Загрузки» + системное уведомление;
- значок в меню приложений, иконка в hicolor, MIME-интеграция внешних ссылок;
- работа на Wayland (через XWayland) и X11, при необходимости — программный рендеринг на NVIDIA.

## Установка

```bash
sudo apt install ./kion-music_1.0.0_all.deb
```

`apt` сам подтянет зависимости: `python3-gi`, `gir1.2-gtk-3.0`,
`gir1.2-webkit2-4.1` (Ubuntu 24.04 / Mint 22) или `gir1.2-webkit2-4.0`
(Ubuntu 22.04 / Mint 21).

Запуск: из меню приложений («КИОН Музыка») или командой `kion-music`.
Удаление: `sudo apt remove kion-music` (профиль в домашнем каталоге не удаляется).

## Переменные окружения

| Переменная | Назначение |
|---|---|
| `KION_URL` | стартовый адрес (по умолчанию `https://music.mts.ru/`) |
| `KION_UA` | свой User-Agent (если сервис начнёт блокировать WebKit) |
| `KION_DEBUG=1` | включить инспектор WebKit (ПКМ → «Просмотреть исходный код») |
| `WEBKIT_DISABLE_DMABUF_RENDERER=1` | программный рендеринг (на NVIDIA выставляется автоматически) |

## Сборка

Структура пакета — в `pkg/` (`DEBIAN/` + дерево `/usr`).

- **Windows** (без dpkg, свой писатель ar/ustar/gzip): `powershell -ExecutionPolicy Bypass -File build.ps1`
- **Linux**: `./build.sh` (использует `dpkg-deb`)

Результат: `kion-music_<версия>_all.deb`.

## Состав пакета

```
/usr/bin/kion-music                                     обёртка запуска (учёт NVIDIA)
/usr/share/kion-music/kion_music.py                     приложение (Python 3 + GTK 3 + WebKit2GTK)
/usr/share/applications/io.github.nikitaaw.KionMusic.desktop              ярлык
/usr/share/metainfo/io.github.nikitaaw.KionMusic.metainfo.xml             AppStream-метаданные
/usr/share/icons/hicolor/{192x192,512x512}/apps/io.github.nikitaaw.KionMusic.png  иконка
```

Те же исходники используются для Flatpak-сборки (манифест
`io.github.nikitaaw.KionMusic.yml` в корне репозитория).

## Правовая оговорка

Пакет не связан с ПАО «МТС» и не содержит кода или контента сервиса.
Товарные знаки «КИОН», «МТС», иконка и контент принадлежат их правообладателям.
Для работы требуется действующая подписка/аккаунт сервиса.
