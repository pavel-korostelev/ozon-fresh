# Ozon Fresh · Икорный джекпот

В пустой корзине Ozon Fresh приоткрыт холодильник. На средней полке стоит миниатюрный автомат с тремя барабанами. Вишня, лимон и морковь уступают место главному выигрышу — трём банкам красной икры.

[Видео из симулятора](Preview/Cart.mp4) · [Корзина](Preview/Cart.png) · [Холодильник целиком](Preview/Fridge.png) · [Автомат](Preview/Open.png) · [Джекпот](Preview/Jackpot.png) · [Модель Blender](Model/FreshFridge.blend)

## Запуск

1. Откройте `OzonFresh.xcodeproj` в Xcode 27.2.
2. Выберите схему `OzonFresh` и симулятор iPhone 17 с iOS 27.2. Нажмите ⌘R.
3. В SwiftUI Preview откройте `OzonFreshApp.swift` для корзины или `JackpotView.swift` для крупного плана. Для UI-тестов нажмите ⌘U.

Минимальная версия системы — iOS 27.0. Все ресурсы входят в проект. Для запуска не нужны сервер, сеть, установка пакетов или Blender. Для физического iPhone выберите свою команду подписи в Signing & Capabilities.

## Что попробовать

1. Нажмите на холодильник. Дверца откроется с 40,5° до 108°, и камера одновременно приблизится к средней полке.
2. Нажмите «Дёрнуть рычаг» или на сам рычаг справа. Барабаны остановятся слева направо через 1,6, 2 и 2,4 секунды. Когда остановится третий, из центра вылетит конфетти. Три банки останутся на экране до следующего запуска.
3. Крестик возвращает в корзину с сохранением прокрутки. Выйти можно и во время игры. При включённом «Уменьшении движения» переход и выигрыш показываются без наезда, вращения и конфетти.

Результат всегда одинаковый. Покупок, ставок и начисления призов в прототипе нет. В [прокручиваемой корзине](Preview/Scrolled.png) можно рассмотреть шесть товаров. При оттягивании страницы вниз под адресом сохраняется сплошной фон.

Адрес, «Начать покупки», фотографии, значки и нижняя панель воспроизводят вид основного экрана. Они не реагируют на нажатия.

## Исходники

| Путь | Содержимое |
| --- | --- |
| [FridgeButton.swift](OzonFresh/Source/FridgeButton.swift) | Переход из текущего положения корзины к аппарату и обратно |
| [JackpotView.swift](OzonFresh/Source/JackpotView.swift) | Кнопка, повторный запуск, разгон и торможение барабанов |
| [SlotFace.swift](OzonFresh/Source/SlotFace.swift) · [Confetti.swift](OzonFresh/Source/Confetti.swift) | Барабаны, рычаг, лампочки и конфетти на SwiftUI Canvas |
| [Icons](Icons) | 17 SVG, включая варианты размеров и состояний. [Все значки на тёмном фоне](Preview/Icons.png) |
| [OzonFresh/Products](OzonFresh/Products) | Шесть сгенерированных фотографий, JPEG 720 × 720 |
| [Model/ProductPrompts.md](Model/ProductPrompts.md) | Запросы для встроенного ImageGen |
| [OzonFresh/Fridge](OzonFresh/Fridge) | 45 кадров перехода, крупный план, лента из восьми символов и 20 положений рычага |
| [Model](Model) | Сцена Blender, скрипты построения модели, рендеринга и проверки зазоров |
| [OzonFreshUITests](OzonFreshUITests) | Запуск с кнопки и рычага, выигрыш и повтор, прерывание и возврат к месту прокрутки |

[Два снимка в Figma](https://www.figma.com/design/ridB7NpBEKi1TrkfMkyFfX/?node-id=2538-8) показывают разные положения исходной корзины размером 402 × 874 pt. Шрифт [Onest](https://github.com/google/fonts/tree/main/ofl/onest) подобран по метрикам. [Лицензия шрифта](OzonFresh/Fonts/OFL.txt) включена в проект. Палитра переведена из Display P3 в sRGB.

Верхняя область отведена под системную строку состояния и Dynamic Island. Адрес закреплён под ней. Индикатор вертикальной прокрутки корзины скрыт.

## Иконки

Контуры восстановлены по растровым референсам. Приложение рисует их из [GlyphPath.swift](OzonFresh/Source/GlyphPath.swift) и подставляет нужный размер и цвет в месте использования. Готовые SVG можно перетащить в Figma. Белые иконки вкладок рассчитаны на тёмный фон. Чтобы обновить SVG после правки контуров, выполните из корня проекта следующие команды.

```sh
mkdir -p .work
swiftc OzonFresh/Source/GlyphPath.swift Icons/Export.swift -o .work/export-icons
.work/export-icons
```

## Модель и движение

В `Model/FreshFridge.blend` аппарат собран в коллекциях 05–08. Чтобы переместить его целиком, выберите `JACKPOT  •  move machine`. У дверцы и рычага отдельные оси вращения `HINGE` и `LEVER`. Лента с продуктами и шрифт упакованы в модель.

| Кадр Blender | Событие |
| --- | --- |
| 1 | Закрытая дверца для проверки зазоров |
| 28 | Стартовое положение в корзине |
| 73 | Крупный план, на котором сохранена сцена |
| 85 | Рычаг опущен |
| 169, 193, 217 | Барабаны по очереди останавливаются на икре |

У каждой полки 11 отдельных прутьев. Мягкие тени за решётками можно настроить в материале `Warm white • cavity` через узел `Soft shadows below the wire shelves`. При сборке из скрипта используйте `shelf_levels` в `Model/build_fridge.py`. В каждой паре первое число задаёт высоту полки, второе — долю яркости стенки в тени. Полки перечислены снизу вверх.

Камера и рычаг отрендерены в Cycles. На крупном плане SwiftUI проецирует те же символы на барабаны. Если меняете ракурс или размеры окон, проверьте привязки в `SlotFace.swift`. Координаты заданы для центрального фрагмента 1200 × 850 в `focus.jpg`.

Чтобы проверить зазоры и обновить ресурсы приложения из сохранённой сцены, выполните команды из корня проекта. Для пробного рендера добавьте к последней команде `--part camera --steps 0 22 44 --output .work/preview`. Без `--metal` рендер пойдёт на CPU.

```sh
BLENDER=/Applications/Blender.app/Contents/MacOS/Blender
"$BLENDER" -b --factory-startup Model/FreshFridge.blend --python-exit-code 1 --python Model/check_clearance.py
"$BLENDER" -b --factory-startup Model/FreshFridge.blend -t 5 --python-exit-code 1 --python Model/render_frames.py -- --metal
```

Для сборки с нуля в Blender 5.2.3 сначала создайте символы в `.work/symbols`, затем соберите сцену. Флаг `--save` перезапишет `FreshFridge.blend`. Вместо него можно использовать `--frames 28 73 217`, чтобы получить пробные кадры в `.work/renders`. После сохранения модели выполните команды проверки и экспорта выше.

```sh
BLENDER=/Applications/Blender.app/Contents/MacOS/Blender
"$BLENDER" -b --factory-startup -t 5 --python-exit-code 1 --python Model/build_symbols.py -- --samples 32
"$BLENDER" -b --factory-startup -t 5 --python-exit-code 1 --python Model/build_fridge.py -- --samples 40 --save
```
