import os
import random
import asyncio
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.types import Message
from dotenv import load_dotenv

load_dotenv()
TOKEN = os.getenv('BOT_TOKEN')
if not TOKEN:
    raise RuntimeError('BOT_TOKEN не найден. Добавь переменную BOT_TOKEN в Railway.')

bot = Bot(token=TOKEN)
dp = Dispatcher()

games = {}
CARD_SIZE = 5
MAX_NUMBER = 75


def make_card():
    nums = random.sample(range(1, MAX_NUMBER + 1), CARD_SIZE * CARD_SIZE)
    return [nums[i:i + CARD_SIZE] for i in range(0, len(nums), CARD_SIZE)]


def card_text(card, drawn):
    text = '🎟 <b>ТВОЯ КАРТОЧКА ЛОТО / БИНГО</b>\n\n'
    for row in card:
        line = ''
        for n in row:
            line += '✅ ' if n in drawn else f'{n:02d} '
        text += line + '\n'
    return text


def has_bingo(card, drawn):
    for row in card:
        if all(n in drawn for n in row):
            return True
    for col in range(CARD_SIZE):
        if all(card[row][col] in drawn for row in range(CARD_SIZE)):
            return True
    if all(card[i][i] in drawn for i in range(CARD_SIZE)):
        return True
    if all(card[i][CARD_SIZE - 1 - i] in drawn for i in range(CARD_SIZE)):
        return True
    return False


async def is_admin(message: Message):
    member = await bot.get_chat_member(message.chat.id, message.from_user.id)
    return member.status in ['creator', 'administrator']


@dp.message(Command('start'))
async def start(message: Message):
    await message.answer(
        '🎲 <b>KRISS LOTO BOT</b>\n\n'
        'Команды:\n'
        '/newgame — начать игру\n'
        '/join — вступить\n'
        '/card — моя карточка\n'
        '/draw — вытянуть число\n'
        '/check — проверить бинго\n'
        '/players — игроки\n'
        '/stopgame — остановить игру',
        parse_mode='HTML'
    )


@dp.message(Command('newgame'))
async def newgame(message: Message):
    if not await is_admin(message):
        await message.answer('⛔ Запускать игру может только админ чата.')
        return
    games[message.chat.id] = {
        'active': True,
        'players': {},
        'drawn': [],
        'left': list(range(1, MAX_NUMBER + 1))
    }
    await message.answer('🎉 <b>ИГРА ЛОТО / БИНГО НАЧАЛАСЬ!</b>\n\nПиши /join чтобы войти в игру 🎟', parse_mode='HTML')


@dp.message(Command('join'))
async def join(message: Message):
    game = games.get(message.chat.id)
    if not game or not game['active']:
        await message.answer('❌ Активной игры нет. Админ должен написать /newgame')
        return
    uid = message.from_user.id
    if uid in game['players']:
        await message.answer('✅ Ты уже в игре.')
        return
    card = make_card()
    game['players'][uid] = {'name': message.from_user.full_name, 'card': card}
    await message.answer(f'🎟 {message.from_user.full_name}, ты в игре!')
    await message.answer(card_text(card, game['drawn']), parse_mode='HTML')


@dp.message(Command('card'))
async def card(message: Message):
    game = games.get(message.chat.id)
    if not game:
        await message.answer('❌ Игры сейчас нет.')
        return
    player = game['players'].get(message.from_user.id)
    if not player:
        await message.answer('❌ Ты не участвуешь. Напиши /join')
        return
    await message.answer(card_text(player['card'], game['drawn']), parse_mode='HTML')


@dp.message(Command('draw'))
async def draw(message: Message):
    if not await is_admin(message):
        await message.answer('⛔ Тянуть числа может только админ.')
        return
    game = games.get(message.chat.id)
    if not game or not game['active']:
        await message.answer('❌ Активной игры нет.')
        return
    if not game['left']:
        await message.answer('🏁 Все числа уже выпали.')
        return
    number = random.choice(game['left'])
    game['left'].remove(number)
    game['drawn'].append(number)
    await message.answer(f'🎲 Выпало число: <b>{number}</b>\n\n📌 Выпавшие числа:\n{", ".join(map(str, game["drawn"]))}', parse_mode='HTML')


@dp.message(Command('check'))
async def check(message: Message):
    game = games.get(message.chat.id)
    if not game:
        await message.answer('❌ Игры сейчас нет.')
        return
    player = game['players'].get(message.from_user.id)
    if not player:
        await message.answer('❌ Ты не участвуешь.')
        return
    if has_bingo(player['card'], game['drawn']):
        game['active'] = False
        await message.answer(f'🏆 <b>БИНГО!</b>\n\n🎉 Победитель: {player["name"]}\n🎁 Поздравляем!', parse_mode='HTML')
    else:
        await message.answer('❌ Бинго пока нет. Ждём следующие числа 🎲')


@dp.message(Command('players'))
async def players(message: Message):
    game = games.get(message.chat.id)
    if not game:
        await message.answer('❌ Игры сейчас нет.')
        return
    if not game['players']:
        await message.answer('👥 Игроков пока нет.')
        return
    text = '👥 <b>ИГРОКИ:</b>\n\n'
    for i, p in enumerate(game['players'].values(), start=1):
        text += f'{i}. {p["name"]}\n'
    await message.answer(text, parse_mode='HTML')


@dp.message(Command('stopgame'))
async def stopgame(message: Message):
    if not await is_admin(message):
        await message.answer('⛔ Остановить игру может только админ.')
        return
    game = games.get(message.chat.id)
    if game:
        game['active'] = False
        await message.answer('🛑 Игра остановлена.')
    else:
        await message.answer('❌ Игры сейчас нет.')


async def main():
    await dp.start_polling(bot)


if __name__ == '__main__':
    asyncio.run(main())
