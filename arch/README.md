# КИОН Музыка — Arch Linux / Arch Linux ARM

Пакет `kion-music` для Arch Linux. Исходники те же, что в `../linux/pkg/`.

## Установка готового пакета

```bash
sudo pacman -U kion-music-1.0.2-1-any.pkg.tar.zst
```

Зависимости: `python`, `python-gobject`, `gtk3`, `webkit2gtk-4.1`.

## Сборка из PKGBUILD

```bash
makepkg -si
```

Или без установки: `makepkg -f` (результат — `kion-music-<версия>-<rel>-any.pkg.tar.zst`).
