# Ozon Fresh · Икорск

В пустой корзине Ozon Fresh приоткрыт холодильник. На средней полке стоит игровой автомат «Икорск», под ним — хлеб с маслом. На барабанах выпадают три банки красной икры. На бутерброд падает одна икринка.

[Видео из симулятора](Preview/Cart.mp4) · [Корзина](Preview/Cart.png) · [Холодильник целиком](Preview/Fridge.png) · [Автомат](Preview/Open.png) · [Вращение](Preview/Spin.png) · [Выигрыш](Preview/Jackpot.png) · [Бутерброд](Preview/Prize.png) · [Модель Blender](Model/FreshFridge.blend)

## Студийные материалы

[![Икорск в ожидании, во время вращения и после выигрыша](Preview/Studio/States.png)](Preview/Studio/States.png)

[Ролик 60 кадров/с](Preview/Studio/Ikorsk.mp4) · [Сравнение «Было и стало»](Preview/Studio/Ikorsk-Before-After.mp4) · [Ожидание](Preview/Studio/Idle.png) · [Вращение](Preview/Studio/Spin.png) · [Выигрыш](Preview/Studio/Win.png)

Для этих кадров в Blender отдельно настроены свет, материалы и камера. В сравнительном ролике слева показан вид автомата в прототипе, справа — студийная версия. Приложение использует ресурсы из `OzonFresh/Fridge`. Папка `Preview` в сборку не входит.

## Запуск

1. Откройте `OzonFresh.xcodeproj` в Xcode 27.2.
2. Выберите схему `OzonFresh` и симулятор iPhone 18 Pro с iOS 27.2. Нажмите ⌘R.
3. В SwiftUI Preview откройте `OzonFreshApp.swift` для корзины или `JackpotView.swift` для крупного плана. Для UI-тестов нажмите ⌘U.

Минимальная версия системы — iOS 27.0. Все ресурсы входят в проект. Для запуска не нужны сервер, сеть, установка пакетов или Blender. Для физического iPhone выберите свою команду подписи в Signing & Capabilities.

## Что попробовать

1. Нажмите на холодильник. Дверца откроется с 40,5° до 108°, и камера одновременно приблизится к средней полке. В корзине, во время перехода и в ожидании игры лампочки светятся ровным тёплым светом.
2. Нажмите «Дёрнуть рычаг» или на рычаг справа. Свет станет синим, по краю автомата побегут огоньки. Барабаны плавно замедлятся и остановятся слева направо через 1,6, 2 и 2,4 секунды.
3. На третьей банке лампочки начнут пульсировать вместе, холодильник озарится тёплым светом и вылетит конфетти. Через полсекунды из лотка выкатится икринка, дважды отскочит и останется на масле. Подсветка плавно вернётся к ровному свечению.
4. Крестик в любой момент возвращает в корзину с сохранением прокрутки. При включённом «Уменьшении движения» сразу виден крупный план, а розыгрыш сокращён до смены символов и появления приза.

Результат всегда одинаковый. Покупок, ставок и начисления призов в прототипе нет. В [прокручиваемой корзине](Preview/Scrolled.png) можно рассмотреть шесть товаров. При оттягивании страницы вниз под адресом сохраняется сплошной фон.

Адрес, «Начать покупки», фотографии, значки и нижняя панель воспроизводят вид основного экрана. Они не реагируют на нажатия.

## Исходники

| Путь | Содержимое |
| --- | --- |
| [FridgeButton.swift](OzonFresh/Source/FridgeButton.swift) | Переход из текущего положения корзины к аппарату и обратно |
| [FridgeArt.swift](OzonFresh/Source/FridgeArt.swift) | Фоновая подготовка изображений автомата и ближайших кадров камеры |
| [JackpotView.swift](OzonFresh/Source/JackpotView.swift) · [SlotSpin.swift](OzonFresh/Source/SlotSpin.swift) | Кнопка, повторный запуск, разгон и торможение барабанов |
| [SlotFace.swift](OzonFresh/Source/SlotFace.swift) · [Confetti.swift](OzonFresh/Source/Confetti.swift) | Барабаны, рычаг, лампочки и конфетти на SwiftUI Canvas |
| [PrizeView.swift](OzonFresh/Source/PrizeView.swift) | Траектория икринки, перекрытие передним краем полки и тень на масле |
| [Icons](Icons) | 17 SVG, включая варианты размеров и состояний. [Все значки на тёмном фоне](Preview/Icons.png) |
| [OzonFresh/Products](OzonFresh/Products) | Шесть сгенерированных фотографий, JPEG 720 × 720 |
| [Model/ProductPrompts.md](Model/ProductPrompts.md) | Запросы для встроенного ImageGen |
| [OzonFresh/Fridge](OzonFresh/Fridge) | 45 кадров перехода, три варианта света, восемь символов, 25 положений рычага, икринка и координаты движения |
| [Model](Model) | Сцена Blender, скрипты построения модели, рендеринга и проверки зазоров |
| [OzonFreshUITests](OzonFreshUITests) | Запуск с кнопки и рычага, выигрыш и повтор, прерывание и возврат к месту прокрутки |

При открытии приложение в фоне готовит изображения и заранее собирает игровой экран. Камера хранит текущий кадр и до двух следующих. Если нужный кадр ещё не готов, приложение читает его из комплекта ресурсов. Во время первого вращения загружается свет выигрыша. При повторной игре в том же сеансе он уже готов. После закрытия игры приложение освобождает изображения автомата.

[Сравнение производительности приложения и сцены Blender](Performance.md)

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

В `Model/FreshFridge.blend` аппарат собран в коллекциях 05–08, блюдце, хлеб, масло и икринка — в коллекции 09. Чтобы переместить автомат целиком, выберите `JACKPOT  •  move machine`. У дверцы и рычага отдельные оси вращения `HINGE` и `LEVER`. Лента с продуктами и шрифт вывески упакованы в модель.

Для просмотра анимации откройте [FreshFridge-Playback.blend](Model/FreshFridge-Playback.blend). В этой копии Blender заранее применил модификаторы 14 деталей корпуса вокруг барабанов. Геометрия, освещение и анимация сохранены. Для редактирования модификаторов используйте [FreshFridge.blend](Model/FreshFridge.blend). После правок сохраните исходник и пересоберите копию из корня проекта.

```sh
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python-exit-code 1 --python Model/build_playback.py
```

| Кадр Blender | Событие |
| --- | --- |
| 1 | Закрытая дверца для проверки зазоров |
| 28 | Стартовое положение в корзине |
| 73 | Крупный план, на котором сохранена сцена |
| 85 | Рычаг опущен |
| 169, 193, 217 | Остановки на икре слева направо |
| 247 | Из лотка появляется икринка |
| 276, 292, 304 | Два отскока и остановка на масле |

Над вывеской нет решётки. На каждой из двух оставшихся полок по 11 отдельных прутьев. Тени за ними можно настроить в материале `Porcelain • cavity` через узел `Soft shadows below the wire shelves`. При сборке из скрипта используйте `shelf_levels` в `Model/build_fridge.py`. В каждой паре первое число задаёт высоту полки, второе — долю яркости стенки в тени. Полки перечислены снизу вверх.

Камера, свет, корпус, рычаг и икринка отрендерены в Cycles. В приложении SwiftUI проецирует символы на барабаны и рисует конфетти. Экспорт из Blender записывает координаты лампочек и 59 положений икринки в `motion.json`. Для фона используется кадр 1200 × 3000, для автомата — его центральный фрагмент 1200 × 1080. После правок камеры проверьте окна в `SlotFace.swift` и маску полки в `PrizeView.swift`.

При экспорте функция `warm_bulbs` в [render_frames.py](Model/render_frames.py) добавляет золотистый ореол видимым лампочкам во всех кадрах камеры и на корпусе автомата. Размер ореола зависит от размера лампочки в кадре. SwiftUI анимирует подсветку только во время вращения и выигрыша.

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

## Как обновить рендеры для Preview

Из корня проекта выполните нужные команды. Первая создаёт общий вид холодильника после выигрыша в `Preview/Fridge.png`. Вторая создаёт три студийных кадра в `Preview/Studio`. Для пробных кадров уберите `--final`, и Blender сохранит их в `.work/proofs`.

```sh
BLENDER=/Applications/Blender.app/Contents/MacOS/Blender
"$BLENDER" -b --factory-startup --disable-autoexec Model/FreshFridge.blend --python-exit-code 1 --python Model/render_frames.py -- --metal --part portrait
"$BLENDER" -b --factory-startup --disable-autoexec --python-exit-code 1 --python Model/render_stills.py -- --metal --final
```

Для [студийного ролика](Preview/Studio/Ikorsk.mp4) сначала отрендерите слои, затем соберите их через Python из Blender 5.2 и FFmpeg. После изменений в сцене используйте `--force`, чтобы пересчитать слои в `.work/motion/passes`. При продолжении прерванного рендера уберите этот флаг.

```sh
BLENDER=/Applications/Blender.app/Contents/MacOS/Blender
"$BLENDER" -b --factory-startup --disable-autoexec --python-exit-code 1 --python Model/render_transition.py -- --metal --force
/Applications/Blender.app/Contents/Resources/5.2/python/bin/python3.13 Model/compose_transition.py
```
