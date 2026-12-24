# Kalit, версия 6: точно по образцам (Blender Cycles), 24.12.2026

- `01–04` гостиная, `05–06` кухня, `07–08` спальня, `09–12` дом и улица, `13–16` ванная, `17–20` прихожая

Сцены в `tools/blender`: `kalit_living.py`, `kalit_kitchen.py`, `kalit_master.py`, `kalit_bath6.py`, `kalit_hall6.py` (общее для двух последних: `kalit_v6.py`); улица: `kalit_tower.py`, поверх неё `kalit_street6.py` (липы и клёны, люди с фотоскана, асфальт, свет витрин). Расстановка людей: `street6_people.txt`.

Свет (`kalit_render.py`, затем `denoise.py`, `finish.py`), у комнат фон `back=buikslotermeerplein_8k.hdr spots=9`:
- гостиная: wb 5200, ev 1.85, `sun=20 sun_dir=16,222 sky=4.5 rot=170`
- кухня: wb 5800, ev 0, `sun=24 sun_dir=13,60 sky=3 led=30`
- спальня: wb 5500, ev 1.35, `sun=12 sun_dir=20,300 sky=4.5 spots=10 rot=170`
- ванная: wb 5200, ev 1.15, `sun=20 sun_dir=18,300 sky=4 rot=170`
- прихожая: wb 5200, ev 1.35, `sun=13 sun_dir=14,78 sky=4.5 spots=11 rot=170`
- улица: wb 6700, ev .75, `sun=15 sun_dir=25,-72 sky=1.35 depth=1`, небо kloofendal_48d, дымка `haze=520,.64,.59,.54`

Рисунок ширмы и прочие детали сделаны нами; картинки-образцы в работу не вставлены.
Авторы моделей: `assets-inbox/CREDITS.md`.
