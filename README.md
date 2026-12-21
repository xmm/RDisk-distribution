# RDisk для macOS

<img src="website/assets/rdisk.png" width="100" alt="RDisk">

Просматривайте Яндекс Диск, выбирайте папки для синхронизации и открывайте файлы в Finder. Для работы нужны Mac с Apple Silicon, macOS 14 или новее и аккаунт Яндекс Диска.

[Сайт RDisk · Установка и ограничения](https://rdisk.xmmdev.app/) · [Выпуски](https://github.com/xmm/RDisk-distribution/releases) · [Что изменилось](CHANGELOG.md)

## Установка через Homebrew

```sh
brew install --cask xmm/rdisk/rdisk
```

[Собственный tap RDisk](https://github.com/xmm/homebrew-rdisk) скачивает опубликованный DMG и проверяет SHA-256. При первом запуске следуйте [инструкции сайта](https://rdisk.xmmdev.app/#install).

## Нативный RDisk

RDisk разработан на Swift специально для Apple Silicon (ARM64).
Нативный интерфейс macOS без WebView обеспечивает быстрый отклик
и привычный пользовательский опыт. Интеграция с Finder позволяет
работать с Яндекс Диском прямо в файловой системе macOS.

**Перед установкой** учтите, что у версии 0.9.0 нет подписи Developer ID и нотариального заверения Apple. Gatekeeper блокирует первый запуск. Проверки ограничены одним Mac. Храните резервные копии важных файлов отдельно.

Здесь публикуются сайт, условия и готовые выпуски RDisk. Для личного некоммерческого использования приложение бесплатно. Неизменённым DMG можно бесплатно делиться вместе с условиями и уведомлениями.

- [Условия RDisk 0.9.0](licenses/RDisk-0.9.0.txt)
- [Лицензия GRDB.swift 7.12.1](licenses/GRDB.swift-7.12.1.txt)
- [Сообщить об ошибке](https://github.com/xmm/RDisk-distribution/issues/new).

При сообщении об ошибке, укажите версии macOS и RDisk и шаги для воспроизведения. Не публикуйте токены, личные данные, имена файлов и полные журналы.

<img src="website/assets/yandex-disk-mark.svg" width="36" alt="Яндекс Диск"> RDisk использует технологию Яндекса — API Яндекс Диска. Яндекс не разрабатывает и не поддерживает RDisk.

© 2026 xmmdev.app
