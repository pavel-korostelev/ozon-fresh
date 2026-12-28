# Ozon Fresh · Икорск

В пустой корзине Ozon Fresh приоткрыт холодильник. На средней полке стоит игровой автомат «Икорск», под ним — хлеб с маслом. На барабанах выпадают три банки красной икры. На бутерброд падает одна икринка.

[Видео из симулятора](Preview/Cart.mp4) · [Корзина](Preview/Cart.png) · [Холодильник целиком](Preview/Fridge.png) · [Автомат](Preview/Open.png) · [Вращение](Preview/Spin.png) · [Выигрыш](Preview/Jackpot.png) · [Бутерброд](Preview/Prize.png) · [Модель Blender](Model/FreshFridge.blend)

## Студийные материалы

[![Икорск в ожидании, во время вращения и после выигрыша](Preview/Studio/States.png)](Preview/Studio/States.png)

[Ролик 60 кадров/с](Preview/Studio/Ikorsk.mp4) · [Сравнение «Было и стало»](Preview/Studio/Ikorsk-Before-After.mp4) · [Ожидание](Preview/Studio/Idle.png) · [Вращение](Preview/Studio/Spin.png) · [Выигрыш](Preview/Studio/Win.png)

В сравнительном ролике слева показан прежний вариант, справа — студийная версия. В сборку OzonFresh входят только два файла из `Preview/Studio` — [первый раунд](Preview/Studio/Ikorsk.mp4) и [повтор с трёх банок](Preview/Studio/Ikorsk-Replay.mp4). Оба воспроизводятся локально при 1200 × 1710 и 60 кадр/с. Отдельный [стенд воспроизведения](PlayerLab/README.md) сохраняет исходный сценарий с возвратом к фруктам.

## Запуск

1. Откройте `OzonFresh.xcodeproj` в Xcode 27.2.
2. Выберите схему `OzonFresh` и симулятор iPhone 18 Pro с iOS 27.2. Нажмите ⌘R.
3. В SwiftUI Preview откройте `OzonFreshApp.swift` для корзины, `JackpotView.swift` для крупного плана или `CaviarPromoView.swift` для окна с промокодом. Для UI-тестов нажмите ⌘U.

Минимальная версия системы — iOS 27.0. Все ресурсы входят в проект. Для запуска не нужны сервер, сеть, установка пакетов или Blender. Для физического iPhone выберите свою команду подписи в Signing & Capabilities.

## Что попробовать

1. Нажмите на холодильник. Дверца откроется с 40,5° до 108°, и камера одновременно приблизится к средней полке. В корзине, во время перехода и в ожидании игры лампочки светятся ровным тёплым светом.
2. Нажмите «Дёрнуть рычаг» или на рычаг справа. По краю автомата побегут огоньки. Освещение холодильника останется таким же, как в ожидании. Барабаны плавно замедлятся и остановятся слева направо через 1,6, 2 и 2,4 секунды.
3. После остановки третьего барабана холодильник озарится золотым светом, лампочки начнут пульсировать вместе. Через полсекунды из лотка выкатится икринка, дважды отскочит и останется на масле.
4. Когда икринка остановится, поверх автомата появится [окно с промокодом](Preview/Promo.png) `IKOROCHKA` и одновременно разлетятся конфетти. Промокод даёт скидку 67% на красную икру в Ozon Fresh. Нажмите «Скопировать промокод». Отсчёт 15 минут продолжается в фоне. Когда время истечёт, копирование отключится.
5. Закройте окно крестиком или нажатием на затемнение. Можно снова нажать на рычаг. Барабаны начнут движение с трёх банок, а после выигрыша отсчёт начнётся заново.
6. Крестик на экране автомата возвращает в корзину с сохранением прокрутки. При включённом «Уменьшении движения» сразу виден крупный план, а после короткой смены символов появляются икринка и промокод.

Результат всегда одинаковый. Промокод демонстрационный. Покупок, ставок и начисления призов в прототипе нет. В [прокручиваемой корзине](Preview/Scrolled.png) можно рассмотреть шесть товаров. При оттягивании страницы вниз под адресом сохраняется сплошной фон.

Адрес, «Начать покупки», фотографии, значки и нижняя панель воспроизводят вид основного экрана. Они не реагируют на нажатия.

## Исходники

| Путь | Содержимое |
| --- | --- |
| [FridgeButton.swift](OzonFresh/Source/FridgeButton.swift) | Переход из текущего положения корзины к аппарату и обратно |
| [StudioMovie.swift](OzonFresh/Source/StudioMovie.swift) | Подготовка роликов, подсказка, запуск, повтор и пауза в фоне |
| [FridgeArt.swift](OzonFresh/Source/FridgeArt.swift) | Ресурсы сеанса и фоновая подготовка ближайших кадров камеры |
| [JackpotView.swift](OzonFresh/Source/JackpotView.swift) · [SlotSpin.swift](OzonFresh/Source/SlotSpin.swift) | Управление, тактильная отдача, VoiceOver и время остановок |
| [CaviarPromoView.swift](OzonFresh/Source/CaviarPromoView.swift) | Окно выигрыша, копирование промокода и обратный отсчёт. Банка — прозрачный рендер `caviar.png` из `.work/symbols` |
| [Confetti.swift](OzonFresh/Source/Confetti.swift) | Конфетти при открытии промокода в обоих режимах отрисовки. При уменьшении движения эффект отключён |
| [SlotFace.swift](OzonFresh/Source/SlotFace.swift) · [PrizeView.swift](OzonFresh/Source/PrizeView.swift) | Альтернативная отрисовка для настроек доступности и на случай ошибки плеера |
| [Icons](Icons) | 17 SVG, включая варианты размеров и состояний. [Все значки на тёмном фоне](Preview/Icons.png) |
| [OzonFresh/Products](OzonFresh/Products) | Шесть сгенерированных фотографий, JPEG 720 × 720 |
| [Model/ProductPrompts.md](Model/ProductPrompts.md) | Запросы для встроенного ImageGen |
| [OzonFresh/Fridge](OzonFresh/Fridge) | 45 кадров перехода, два варианта света, восемь символов, 25 положений рычага, икринка и координаты движения |
| [Model](Model) | Сцена Blender, скрипты построения модели, рендеринга и проверки зазоров |
| [OzonFreshUITests](OzonFreshUITests) | Запуск с кнопки и рычага, выигрыш и повтор, прерывание и возврат к месту прокрутки |

Во время приближения приложение готовит два слоя AVPlayerLayer. Первый показывает подсказку и останавливается перед движением рычага. Второй уже стоит на кадре 73, поэтому нажать можно даже во время подсказки. В ходе игры освободившийся слой готовит повтор. Остановки, тактильная отдача и объявление выигрыша привязаны к позиции видео. После закрытия плееры освобождают ролики.

Камера хранит текущий кадр и до двух следующих. Последний кадр служит фоном сверху и снизу от ролика. При уменьшении движения или приглушении вспышек SwiftUI рисует отдельные слои, чтобы сократить анимацию либо отключить мигание.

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

Отражённый свет верхней лампы на стенках настраивается в `liner_bounce` в [render_stills.py](Model/render_stills.py). Верхняя пара источников освещает зазоры по бокам автомата, нижняя продолжает свет под решёткой. В ожидании и при вращении свет холодный. После остановки третьего барабана он становится золотистым. Настройка общая для кадров открытия, студийных роликов и режима уменьшенного движения.

Студийная камера, свет, корпус, рычаг и икринка отрендерены в Cycles. Оба ролика используют проекцию шириной 1200 пикселей. Верхний край ролика соответствует строке 690 в полном кадре высотой 3000 пикселей. Конфетти рисует SwiftUI поверх окна с промокодом. В режиме с отдельными слоями SwiftUI также проецирует символы на барабаны. Для этого режима Blender записывает координаты лампочек и 59 положений икринки в `motion.json`. После правок камеры проверьте окна в `SlotFace.swift` и маску полки в `PrizeView.swift`.

Сначала обновите копию для просмотра после правок в исходной сцене. Затем выполните команды из корня проекта. Они проверяют зазоры, собирают ресурсы для режимов доступности и обновляют 45 кадров камеры. Для пробного рендера добавьте к последней команде `--steps 0 22 44 --output .work/preview`. Без `--metal` рендер пойдёт на CPU.

Флаг `--studio-camera` сохраняет бирюзовый цвет холодильника в корзине. Blender отдельно рендерит эмаль, ручку и наружную отделку со светом из `FreshFridge.blend`. Автомат и полки освещены так же, как в студийном ролике. Когда дверца уходит из кадра, блик на верхнем крае плавно переходит в студийный. Приложение использует уже собранные кадры для открытия и закрытия.

```sh
BLENDER=/Applications/Blender.app/Contents/MacOS/Blender
"$BLENDER" -b --factory-startup Model/FreshFridge.blend --python-exit-code 1 --python Model/check_clearance.py
"$BLENDER" -b --factory-startup Model/FreshFridge.blend -t 5 --python-exit-code 1 --python Model/render_frames.py -- --metal
"$BLENDER" -b --factory-startup --disable-autoexec -t 5 --python-exit-code 1 --python Model/render_frames.py -- --metal --part camera --studio-camera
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

Для [студийного ролика](Preview/Studio/Ikorsk.mp4) сначала отрендерите слои, затем соберите их через Python из Blender 5.2 и FFmpeg. После изменений в сцене используйте `--force`, чтобы пересчитать слои в `.work/motion/passes`. При продолжении прерванного рендера уберите этот флаг. Слой `foil` нужен только для отдельных пробных кадров с конфетти.

```sh
BLENDER=/Applications/Blender.app/Contents/MacOS/Blender
"$BLENDER" -b --factory-startup --disable-autoexec --python-exit-code 1 --python Model/render_transition.py -- --metal --force --parts Idle Spin Win rig arm prize
/Applications/Blender.app/Contents/Resources/5.2/python/bin/python3.13 Model/compose_transition.py
/Applications/Blender.app/Contents/Resources/5.2/python/bin/python3.13 Model/compose_transition.py --replay
```
