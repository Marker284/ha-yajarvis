<p align="center"><img src="docs/hero.png" alt="Карточки YaJarvis на панели Home Assistant: плеер, состояние Джарвиса, команды и громкость голоса" width="100%"></p>

# YaJarvis для Home Assistant

[![release](https://img.shields.io/github/v/release/Marker284/ha-yajarvis?color=23232e&labelColor=14141b&style=flat-square)](https://github.com/Marker284/ha-yajarvis/releases/latest)
[![hassfest](https://img.shields.io/github/actions/workflow/status/Marker284/ha-yajarvis/hassfest.yml?color=23232e&labelColor=14141b&style=flat-square&label=hassfest)](https://github.com/Marker284/ha-yajarvis/actions)
[![license](https://img.shields.io/badge/license-MIT-23232e?color=23232e&labelColor=14141b&style=flat-square)](LICENSE)

[![Добавить в Marketplace](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=Marker284&repository=ha-yajarvis&category=integration)
[![Подключить колонку](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=yajarvis)

Управление Яндекс Станцией с [YaJarvis](https://github.com/newfpv/YaJarvis) из Home Assistant: музыка, объявления голосом, Джарвис в Assist, кнопки и датчики. Всё идёт по домашней сети, без облака и дополнительных пакетов.

*English: local Home Assistant integration for Yandex Station speakers running YaJarvis. The UI is translated to English and Russian.*

## Что появляется

| Что | Зачем |
|---|---|
| Плеер | Громкость, пауза, треки, перемотка, обложка, выбор источника, запуск музыки по запросу |
| Ассистент | Джарвис как собеседник в Assist: *Настройки → Голосовые ассистенты* |
| Объявление | `notify.send_message` голосом Джарвиса |
| Кнопки | Поговорить, Стоп, Выключить сигнал таймера |
| Поля «Сказать голосом» и «Команда» | Для карточек: напечатал — колонка сказала или сделала |
| Переключатели | Микрофон, слово активации |
| Выбор ассистента, громкость голоса | То же, что в панели |
| Датчики | Состояние, таймеры, температура, Wi-Fi, память |

Датчики «Последний вопрос» и «Последний ответ» по умолчанию выключены, чтобы разговоры не попадали в историю HA.

## Установка

1. Marketplace (HACS) → ⋮ → *Пользовательские репозитории* → `https://github.com/Marker284/ha-yajarvis`, тип «Интеграция».
2. Установить и перезапустить Home Assistant.
3. Открыть *Настройки → Устройства и службы*: колонка найдётся сама, останется ввести пароль панели. Если не нашлась (другая подсеть, гостевая сеть), *Добавить интеграцию → YaJarvis* и указать адрес.

Пароль нужен только для входа и не сохраняется: в HA остаётся сессия, которая продлевается сама. Если сменить пароль панели, HA попросит войти заново. Если роутер сменит колонке адрес, интеграция подхватит новый по её объявлению в сети.

## Примеры

Включить музыку — запрос такой же, как вслух:

```yaml
action: media_player.play_media
target:
  entity_id: media_player.stantsiia
data:
  media_content_type: music
  media_content_id: Кино Группа крови
```

Музыку ищут источники, установленные на самой колонке (плагины YaJarvis). Источник можно указать явно: `extra: {source: YouTube}`.

Объявление:

```yaml
action: yajarvis.announce
data:
  message: Стирка закончилась
  volume: 30     # только на время объявления
  chime: true
```

Ещё есть `yajarvis.ask` (возвращает ответ в `answer`) и `yajarvis.set_timer`.

## Мультирум с колонками других марок

Синхронной игрой разных колонок в Home Assistant занимается [Music Assistant](https://www.music-assistant.io). Колонку туда добавляет не эта интеграция, а плагин [AirPlay для YaJarvis](https://github.com/Marker284/yajarvis-plugin-airplay): Music Assistant умеет играть на приёмники AirPlay. Эта интеграция при этом показывает, что играет, и управляет громкостью.

Связка с группами Music Assistant пока не проверена на живых колонках.

## Требования

Home Assistant 2026.3 или новее, YaJarvis 0.11 или новее. Проверено на Станции Мини 2.

Логотип использует значок «home» из [Material Design Icons](https://pictogrammers.com/library/mdi/) (Apache 2.0). На картинке демо-данные. Проект неофициальный, лицензия MIT.
