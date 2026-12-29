# КИОН Музыка — десктоп-клиент для Linux и Windows

Неофициальный настольный клиент сервиса «КИОН Музыка» (музыкальный стриминг МТС,
веб-плеер `music.mts.ru`; адрес `music.kion.ru` ведёт туда же).

APK из Huawei AppGallery — Android-сборка, нативно в Linux и Windows она не работает,
поэтому сделаны **нативные клиенты-обёртки** вокруг официального веб-плеера:

| Платформа | Технология | Артефакт |
|---|---|---|
| Ubuntu / Linux Mint | Python 3 + GTK 3 + WebKit2GTK | `kion-music_1.0.0_all.deb` |
| Windows 10/11 x64 | Python + pywebview + Edge WebView2 | `KionMusic.exe` (portable zip) |

## Возможности

- вход в аккаунт, воспроизведение, плейлисты — весь функционал веб-плеера;
- постоянный профиль: вход сохраняется между запусками
  (Linux: `~/.local/share/kion-music`, Windows: `%LOCALAPPDATA%\KionMusic`);
- загрузка треков: на Linux — в «Загрузки» + уведомление, на Windows — диалог сохранения файла;
- горячие клавиши: `F11` — полный экран, `Ctrl+R` / `F5` — обновить,
  `Alt+←` / `Alt+→` — назад/вперёд, `Alt+Home` — на главную,
  `Ctrl+Shift+O` — открыть в браузере, `Ctrl+Q` — выход;
- на Linux — панель управления (назад/вперёд/обновить/главная/меню), ярлык в меню,
  поддержка `mailto:`/внешних схем, обход чёрного экрана на NVIDIA;
- на Windows — окно без лишнего хрома, контекстное меню и ускорители WebView2 отключены.

## Установка

### Linux (Ubuntu 22.04/24.04, Linux Mint 21/22)

```bash
sudo apt install ./linux/kion-music_1.0.0_all.deb
```

Зависимости подтягиваются автоматически: `python3-gi`, `gir1.2-gtk-3.0`,
`gir1.2-webkit2-4.1` (Ubuntu 24.04 / Mint 22) или `gir1.2-webkit2-4.0`
(Ubuntu 22.04 / Mint 21). Запуск — из меню приложений или `kion-music`.

### Windows 10/11 x64

1. Скачайте `KionMusic-1.0.0-win64.zip` из раздела **Releases** и распакуйте.
2. Запустите `KionMusic.exe`.
3. Нужен Microsoft Edge WebView2 Runtime (в Windows 11 уже есть, в Windows 10
   ставится вместе с Microsoft Edge; при отсутствии — [Evergreen Runtime](https://developer.microsoft.com/microsoft-edge/webview2/)).
4. Файл не подписан сертификатом, поэтому SmartScreen может показать предупреждение:
   «Подробнее» → «Выполнить в любом случае».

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

Скрипт создаёт `.venv`, ставит `pywebview` + `pyinstaller` и собирает
`dist\KionMusic.exe` и `dist\KionMusic-1.0.0-win64.zip`.

## Структура репозитория

```
linux/    .deb-пакет: pkg/ (DEBIAN + /usr), build.sh, build.ps1, README.md
windows/  app.py (pywebview), build.ps1, assets/kion-music.ico
ci/       build.yml — workflow GitHub Actions (Linux + Windows);
          для автозапуска перенести в .github/workflows/build.yml
```

## Правовая оговорка

Проект не связан с ПАО «МТС» и не содержит кода или контента сервиса.
Товарные знаки «КИОН», «МТС», иконка и контент принадлежат их правообладателям.
Для работы требуется действующая подписка/аккаунт сервиса.
