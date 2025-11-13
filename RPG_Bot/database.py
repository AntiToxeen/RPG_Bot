import s_taper
from s_taper.consts import INT, KEY, TEXT

scheme = {
    "user_id": INT + KEY,
    "name": TEXT,
    "race": TEXT,
    "hp": INT,
    "max_hp": INT,
    "dmg": INT,
    "lvl": INT,
    "exp": INT
}

scheme_food = {
    "user_id": INT + KEY,
    "food": TEXT
}

db = s_taper.Taper("users","rpg.db").create_table(scheme)
db_food = s_taper.Taper("food","rpg.db").create_table(scheme_food)

races = {
    "Орк":(100,20),
    "Эльф":(85,15),
    "Кайдзю":(125,20),
    "Зараженный":(70,25),
    "Лесной дух":(70,18),
    "Кровавый маг":(90,25)
}

