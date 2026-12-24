# Kalit — дизайн-бриф визуализации (интерьер и фасад)

Цель: кадры уровня архвиз-роликов (Instagram/Behance), а не «3D-макет».
Референсы — публикации реальных проектов (Pinterest без входа в аккаунт поиск не показывает).
Картинки из референсов не копируем и не используем в продукте: берём только стиль, палитру и приёмы.

## Интерьер: «тёплый минимализм» (warm minimalism)

Референсы:
- Warm minimalism contemporary apartment — https://architizer.com/projects/warm-minimalism-contemporary-apartment/
- Natural elegance contemporary apartment — https://architizer.com/projects/natural-elegance-contemporary-apartment/
- Light wood continuity — https://architizer.com/projects/light-wood-continuity/
- Sandtone Apartment (Shilova Studio) — https://www.home-designing.com/?p=211763
- Oaklight Residence — https://www.home-designing.com/?p=211440
- The Bronze Apartment — https://www.home-designing.com/?p=211986
- Alberto Alcocer Apartment (De la Villa Studio) — https://homeadore.com/?p=344726
- Modern minimalist apartment with warm oak — https://stackedhomes.com/inside-a-modern-minimalist-apartment-with-warm-oak-finishes/?bof=1

Палитра и материалы:
| Поверхность | Материал | Цвет / тон |
|---|---|---|
| Пол | светлый дуб, широкая доска, матовый | #C9A882 |
| Стены | тёплая белая штукатурка, мат | #EFEAE2 |
| Акцент (ТВ-стена, остров) | травертин / песчаник | #D8CBB6 |
| Мягкая мебель | букле / лён | #E6DDCF, #B9A88F |
| Акценты | чёрный металл (тонкие профили, ручки, светильники) | #1E1F21 |
| Текстиль | лён: шторы в пол, плед | #ECE4D6 |

Свет: дневной, мягкий, солнце низко (утро или «золотой час»), длинные тени по полу.
Внутри — скрытые LED-линии в потолке (2700–3000 K) и один дизайнерский подвес над столом.
Камера: на высоте 1.2–1.4 м, фокусное 24–28 мм, вертикали строго вертикальны (как в фотографии интерьеров).

Состав сцены («гостиная-кухня» — главный продающий кадр):
открытая кухня с островом из травертина, диван букле у ТВ-стены, журнальный стол, кресло, ковёр,
обеденная группа под подвесным светильником, крупное растение у окна, книги и керамика как декор,
окна в пол со шторами, вид на зелень.

## Фасад и двор: «современный Ташкент премиум»

Референсы:
- Istikbol Street ensemble, Tashkent (Tchoban Voss) — https://tchobanvoss.de/en/projects/french-embassy
- Mustaqillik Avenue residential, Tashkent (Chapman Taylor) — https://chapmantaylor.com/zh/news/design-concept-unveiled-for-mustaqillik-avenue-luxury-residential-development-in-taskent
- Afrosiab residential complex, Tashkent (Chapman Taylor) — https://chapmantaylor.com/news/design-concept-unveiled-for-afrosiab-residential-complex-in-tashkent
- Orient City (GENPRO), Archi.ru — https://archi.ru/en/94568/dykhanie-vostoka
- ArchDaily, тег Tashkent — https://www.archdaily.com/tag/tashkent

Приёмы:
- фасад из светлого натурального камня (известняк/травертин) + тёмные алюминиевые рамы;
- большие окна, глубокие балконы (тень от жары), озеленение на балконах и кровле;
- восточные мотивы: решётки-панджара, ритм вертикальных ламелей;
- двор: зрелые деревья (сохранённые), газоны, мощение из светлого камня, вода (фонтан/арык);
- кадр «вечер»: тёплый свет в окнах, синее небо после заката, подсветка деревьев.

## Как это собирается (технически)
1. Unreal Engine 5.8: сцена по размерам планировки, материалы и свет по брифу.
2. Финальные кадры — Path Tracer (Movie Render Queue): фото, 360°-панорамы по комнатам, пролёты.
3. Сайт/приложение показывают эти рендеры (панорамы — «обзор как человек», VR на телефоне).
4. Ассеты: Poly Haven (CC0) — уже в проекте; Megascans и бесплатные паки Fab — добавляет владелец аккаунта Epic.
