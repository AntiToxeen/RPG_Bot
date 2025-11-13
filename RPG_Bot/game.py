import random
import telebot
import asyncio
from telebot.types import Message, ReplyKeyboardMarkup as rkm, ReplyKeyboardRemove as rkr, InlineKeyboardMarkup as ikm, \
    InlineKeyboardButton as ikb, CallbackQuery
from cfg import TOKEN
from database import *
import datetime as dt

bot = telebot.TeleBot(TOKEN)
temp = {}
clear = rkr()


class Enemy:
    enemies = {
        "Адская гончая": [50, 7, 25],
        "Зловещий маг": [40, 12, 20],
        "Кровожадная тварь": [60, 15, 25],
        "Берсерк-воин": [80, 8, 35],
        "Призрачный убийца": [30, 20, 40],
        "Проклятый рыцарь": [90, 14, 50],
        "Чёрный дракон": [100, 18, 75],
        "Теневой страж": [70, 10, 30]
    }

    def __init__(self, hero_lvl):
        self.name = random.choice(list(self.enemies))
        self.hp = self.enemies[self.name][0] + 15 * (hero_lvl - 1)
        self.dmg = self.enemies[self.name][1] + 5 * (hero_lvl - 1)
        self.exp = self.enemies[self.name][2] * (1 + (hero_lvl * 0.15))


@bot.message_handler(commands=["start"])
def start(m: Message):
    if is_new_player(m):
        temp[m.chat.id] = {}
        reg1(m)
    else:
        menu(m)


@bot.message_handler(commands=["menu"])
def menu(m: Message):
    txt = ("Вы в главном меню, что вы хотите сделать?\n\n"
           "/home - вернуться домой\n"
           "/stats - посмотреть статистику\n"
           "/square - пойти на главную площадь")
    bot.send_message(m.chat.id, txt, reply_markup=clear)


@bot.message_handler(commands=["stats"])
def stats(m: Message):
    player = read_player(m)
    txt = (f"Вот ваши характеристики:\n\n"
           f"Раса: {player[2]}\n"
           f"Здоровье: {player[3]}\n"
           f"Урон: {player[5]}\n"
           f"Опыт: {player[7]}\n"
           f"Уровень: {player[6]}")
    bot.send_message(m.chat.id, txt, reply_markup=clear)
    delay(4)
    menu(m)


@bot.message_handler(commands=["home"])
def home(m: Message):
    kb = rkm(resize_keyboard=True, one_time_keyboard=True)
    kb.row("Поспать 🛏️", "Поесть 🍖")
    kb.row("Вернуться в меню 🚪")
    bot.send_message(m.chat.id, "Вы дома игрок. Что хотите сделать?", reply_markup=kb)
    bot.register_next_step_handler(m, home_handler, kb)


@bot.message_handler(commands=["square"])
def square(m: Message):
    kb = rkm(resize_keyboard=True, one_time_keyboard=True)
    kb.row("Испытание ловкости🤸‍♂️", "Пойти в бой⚔️")
    kb.row("Вернуться в меню 🚪")
    bot.send_message(m.chat.id, "Вы на площади игрок. Что хотите сделать?", reply_markup=kb)
    bot.register_next_step_handler(m, square_handler, kb)


def square_handler(m: Message, kb: rkm):
    if m.text == "Испытание ловкости🤸‍♂️":
        bot.send_message(m.chat.id, "В этом испытании тебе придется отражать атаки с четырех сторон,"
                                    "будь внимателен кнопки будут меняться местами, а время будет ограничено! "
                                    "Всего раундов будет 5")
        delay(3)
        challenge(m)
    elif m.text == "Пойти в бой⚔️":
        new_fight(m)
    elif m.text == "Вернуться в меню 🚪":
        menu(m)
    else:
        bot.send_message(m.chat.id, "Куда ты жмал!?", reply_markup=kb)
        bot.register_next_step_handler(m, square_handler, kb)


def new_fight(m: Message):
    bot.send_message(m.chat.id, "Тебе предстоит сразиться с разными чудищами, будь готов к бою.")
    delay(3)
    enemy = new_enemy(m)
    kb = rkm(resize_keyboard=True, one_time_keyboard=True)
    kb.row("Сражаться⚔️", "Бежать🏃‍♂️")
    bot.send_message(m.chat.id, "Что ты будешь делать?", reply_markup=kb)
    bot.register_next_step_handler(m, fight_handler, enemy, kb)


def fight_handler(m: Message, enemy: Enemy, kb: rkm):
    if m.text == "Сражаться⚔️":
        bot.send_message(m.chat.id, f"Ты сражаешься с {enemy.name}!")
        battle_logic(m, enemy)
    elif m.text == "Бежать🏃‍♂️":
        bot.send_message(m.chat.id, "Ты побежал от боя! Не бойся, всегда можно вернуться.", reply_markup=kb)
        delay(2)
        menu(m)
    else:
        bot.send_message(m.chat.id, "Куда ты жмал!?", reply_markup=kb)
        bot.register_next_step_handler(m, fight_handler, enemy, kb)


def battle_logic(m: Message, enemy: Enemy):
    if player_attack(m, enemy):
        if enemy_attack(m, enemy):
            delay(2)
            battle_logic(m, enemy)
    else:
        player = read_player(m)
        bot.send_message(m.chat.id, f"Ты победил {enemy.name}!", reply_markup=clear)
        # Возможно, нужно обновить статистику игрока
        player[7] += enemy.exp  # Пример добавления опыта или чего-то еще
        write_player(player)
        exp_check(m)
        delay(2)
        menu(m)


def player_attack(m: Message, enemy: Enemy):
    player = read_player(m)
    chance = random.randint(1, 100)
    if chance <= 75:  # обычный удар
        enemy.hp -= player[5]
        bot.send_message(m.chat.id, f"Ты нанес обычный удар ({player[5]})")
    elif chance in range(76, 93):
        enemy.hp -= player[5] * 2
        bot.send_message(m.chat.id, f"Вау, ты нанес крит урон ({player[5] * 2})")  # Сообщаем о крите игроку
    else:
        bot.send_message(m.chat.id, "Ты промахнулся.")
    delay(1)
    if enemy.hp <= 0:
        bot.send_message(m.chat.id, "Ты убил врага.")  # Убиваем врага
        return False
    else:
        bot.send_message(m.chat.id, f"Здоровье врага {enemy.hp}.")  # пишем о ха врага, и продолжаем бой
        delay(1)
        return True


def enemy_attack(m: Message, enemy: Enemy):
    player = read_player(m)
    chance = random.randint(1, 100)

    if chance <= 75:  # обычный удар
        player[3] -= enemy.dmg
        bot.send_message(m.chat.id, f"Враг атаковал тебя обычным ударом ({enemy.dmg})")

    elif chance in range(76, 93):  # критический удар
        player[3] -= enemy.dmg * 2
        bot.send_message(m.chat.id, f"Враг нанес тебе критический удар ({enemy.dmg * 2})")

    else:  # промах
        bot.send_message(m.chat.id, "Враг промахнулся и ничего не сделал.")
    write_player(player)
    delay(1)

    if player[3] <= 0:
        player[3] = 1
        player[7] = 0
        write_player(player)
        bot.send_message(m.chat.id, "Ты проиграл и остался на волосок от смерти. Из-за поражения ты "
                                    "потерял свой опыт", reply_markup=clear)
        delay(2)
        menu(m)
        return

    else:
        bot.send_message(m.chat.id, f"Твое здоровье: {player[3]}.")  # пишем о hp игрока
        delay(1)
        return True


def new_enemy(m: Message):
    player = read_player(m)
    enemy = Enemy(player[6])
    bot.send_message(m.chat.id, f"Ты встретил {enemy.name}, его здоровье {enemy.hp}, урон {enemy.dmg},"
                                f" твое здоровье {player[3]}, а урон {player[5]}")
    delay(3)
    return enemy


def home_handler(m: Message, kb: rkm):
    if m.text == "Поспать 🛏️":
        sleep(m)
    elif m.text == "Поесть 🍖":
        eat(m)
    elif m.text == "Вернуться в меню 🚪":
        menu(m)
    else:
        bot.send_message(m.chat.id, "Куда ты жмал!?", reply_markup=kb)
        bot.register_next_step_handler(m, home_handler, kb)


def challenge(m: Message):
    try:
        print(temp[m.chat.id])
    except KeyError:
        temp[m.chat.id] = {}
    try:
        print(temp[m.chat.id]["round"])
    except KeyError:
        temp[m.chat.id]["round"] = 0
    bot.send_message(m.chat.id, "Приготовься к атаке!", reply_markup=clear)
    delay(2)
    sides = ["слева", "справа", "сверху", "снизу"]
    random.shuffle(sides)
    kb = rkm(True, True)
    kb.row(sides[0], sides[1])
    kb.row(sides[2], sides[3])
    side = random.choice(sides)
    bot.send_message(m.chat.id, f"Брат, тебе там атакуют {side}.", reply_markup=kb)
    temp[m.chat.id]["start"] = dt.datetime.now().timestamp()
    bot.register_next_step_handler(m, challenge_handler, side)


def challenge_handler(m: Message, side: str):
    temp[m.chat.id]["end"] = dt.datetime.now().timestamp()
    if temp[m.chat.id]["end"] - temp[m.chat.id]["start"] > 3 or m.text != side:
        bot.send_message(m.chat.id, "Вы проиграли, вы тюньтель!", reply_markup=clear)
        temp[m.chat.id]["round"] = 0
        delay(2)
        menu(m)
    else:
        temp[m.chat.id]["round"] += 1
        if temp[m.chat.id]["round"] < 5:
            bot.send_message(m.chat.id, f"Ты молодец, продолжай в том же духе! Количество пройденных раундов "
                                        f"{temp[m.chat.id]["round"]}", reply_markup=clear)
            delay(2)
            challenge(m)
        else:
            temp[m.chat.id]["round"] = 0
            bot.send_message(m.chat.id, "Ну ты победил, ваще тип!", reply_markup=clear)
            player = read_player(m)
            player[7] += 50 + ((player[6] - 1) * 50)
            write_player(player)
            exp_check(m)
            bot.send_message(m.chat.id, "Твой счет обновлен!", reply_markup=clear)
            delay(2)
            menu(m)


def exp_check(m: Message):
    player = read_player(m)
    max_exp = 100 * player[6]
    if player[7] >= max_exp:
        player[7] -= max_exp
        player[4] += 10
        player[3] = player[4]
        player[5] += 3
        player[6] += 1
        write_player(player)
        bot.send_message(m.chat.id, "Вы подняли уровень, ваше макс.здоровье повышено на 10, урон повышен на 3")
        delay(2)


@bot.message_handler(commands=["add_heal"])
def add_heal(m: Message):
    user_id, food = db_food.read("user_id", m.chat.id)
    print(food)

    food["Пирожок"] = [15, 15]

    db_food.write([user_id, food])
    bot.send_message(m.chat.id, "Герой получил припасы!")


@bot.callback_query_handler(func=lambda callback: True)
def callback_handler(callback: CallbackQuery):
    print(callback.data)
    if callback.data.startswith("food_"):
        splitted = callback.data.split("_")
        eating(callback.message, splitted[1], splitted[2])
        player = read_player(callback.message)
        bot.answer_callback_query(callback.id, f"Ты съел {splitted[1]}, и он восстановил тебе {splitted[2]} хп.\n"
                                               f"Твое хп теперь {player[3]} единиц", True)
        user_id, food = db_food.read("user_id", callback.message.chat.id)
        if player[3] >= player[4]:
            bot.send_message(callback.message.chat.id, "У тя и так хп на максимуме, иди гуляй.", reply_markup=clear)
            bot.edit_message_reply_markup(callback.message.chat.id, callback.message.message_id)
            delay(3)
            menu(callback.message)

        elif food == {}:
            bot.send_message(callback.message.chat.id, "У тебя нет еды, ты что не видишь!?", reply_markup=clear)
            bot.edit_message_reply_markup(callback.message.chat.id, callback.message.message_id)
            delay(3)
            menu(callback.message)
        else:
            kb = ikm()
            for key in food:
                if food[key][0] > 0:
                    kb.row(ikb(f"{key} - {food[key][0]}шт.   +{food[key][1]}❤️",
                               callback_data=f"food_{key}_{food[key][1]}"))
            kb.row(ikb("Вернуться в меню", callback_data="menu"))
            bot.edit_message_reply_markup(callback.message.chat.id, callback.message.message_id, reply_markup=kb)
    elif callback.data.startswith("sleep_"):
        splitted = callback.data.split("_")
        hp = int(splitted[1])  # Количество хп
        t = round(hp / 3 * 5)  # Количество секунд для сна
        bot.send_message(callback.message.chat.id, f"Ты проспишь {t} секунд, и восстановишь {hp} хп",
                         reply_markup=clear)
        bot.edit_message_reply_markup(callback.message.chat.id, callback.message.message_id)
        delay(t)
        player = read_player(callback.message)
        player[3] += hp
        write_player(player)
        bot.send_message(callback.message.chat.id,
                         f"{player[1].upper()}, ты проснулся! Подготовься к новым приключениям!")
        delay(2)
        menu(callback.message)

    if callback.data == "menu":
        bot.edit_message_reply_markup(callback.message.chat.id, callback.message.message_id)
        menu(callback.message)


def eat(m: Message):
    user_id, food = db_food.read("user_id", m.chat.id)
    player = read_player(m)
    if player[3] >= player[4]:
        bot.send_message(m.chat.id, "У тя и так хп на максимуме, иди гуляй.", reply_markup=clear)
        delay(3)
        menu(m)
    elif food == {}:
        bot.send_message(m.chat.id, "У тебя нет еды, ты что не видишь!?", reply_markup=clear)
        delay(3)
        menu(m)
    else:
        kb = ikm()
        for key in food:
            if food[key][0] > 0:
                kb.row(ikb(f"{key} - {food[key][0]}шт.   +{food[key][1]}❤️",
                           callback_data=f"food_{key}_{food[key][1]}"))
        kb.row(ikb("Вернуться в меню", callback_data="menu"))
        bot.send_message(m.chat.id, "Выбери что хочешь поесть:", reply_markup=kb)


def eating(m: Message, food_type, hp):
    user_id, food = db_food.read("user_id", m.chat.id)
    player = read_player(m)
    if food[food_type][0] == 1:
        del food[food_type]
    else:
        food[food_type][0] -= 1
    db_food.write([user_id, food])
    player[3] += int(hp)
    if player[3] > player[4]:
        player[3] = player[4]
    write_player(player)
    print("Игрок поел")


def sleep(m: Message):
    player = read_player(m)
    if player[3] >= player[4]:
        bot.send_message(m.chat.id, "У тя и так хп на максимуме, иди гуляй.", reply_markup=clear)
        delay(3)
        menu(m)
    else:
        hp_need = player[4] - player[3]
        kb = ikm()
        kb.row(ikb(f"Лечь спать +{hp_need}❤️", callback_data=f"sleep_{hp_need}"))
        kb.row(ikb("Вернуться в меню", callback_data="menu"))
        bot.send_message(m.chat.id, "Хочешь лечь спать?", reply_markup=kb)


def is_new_player(m: Message):
    players = db.read_all()
    for player in players:
        if player[0] == m.chat.id:
            return False
    return True


def read_player(m: Message):
    return db.read("user_id", m.chat.id)


def write_player(player_list: list):
    db.write(player_list)


def delay(sec: int):
    asyncio.run(asyncio.sleep(sec))


def reg1(m: Message):
    bot.send_message(m.chat.id, "Добро пожаловать в нашу РПГ - игру!. Как вас зовут?")
    bot.register_next_step_handler(m, reg2)


def reg2(m: Message):
    temp[m.chat.id]["name"] = m.text
    kb = rkm(resize_keyboard=True, one_time_keyboard=True)
    for race in list(races):
        kb.row(race)
    bot.send_message(m.chat.id, "Выберите за какую расу вы хотите играть.", reply_markup=kb)
    bot.register_next_step_handler(m, reg3)


def reg3(m: Message):
    temp[m.chat.id]["race"] = m.text
    hp, dmg = races[temp[m.chat.id]["race"]]
    db.write([m.chat.id, temp[m.chat.id]["name"], temp[m.chat.id]["race"], hp, hp, dmg, 1, 0])
    db_food.write([m.chat.id, {}])
    bot.send_message(m.chat.id, "Идет создание персонажа...", reply_markup=clear)
    delay(3)
    menu(m)


bot.infinity_polling()
