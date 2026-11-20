import html

from telegram import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message, Update
from telegram.constants import ParseMode
from telegram.ext import ContextTypes

from autosnab_bot.services.price_sources import PriceSource, get_sources
from autosnab_bot.services.response import send_response
from autosnab_bot.services.type_menu import USER_SOURCE, USER_TYPE_FILTER, user_source, user_type_filter
from autosnab_bot.services.validate_user import validate_user

CALLBACK_PREFIX = 'src:'


@validate_user
async def choose_source(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    current = user_source(context)
    await send_response(
        update,
        context,
        response=_menu_title(current),
        keyboard=_source_keyboard(get_sources(), current),
    )


@validate_user
async def set_source(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    if query is None or query.data is None:
        return
    await query.answer()
    sources = get_sources()
    key = query.data.removeprefix(CALLBACK_PREFIX)
    source = next((entry for entry in sources if entry.key == key), None)
    if source is None or context.user_data is None:
        return
    context.user_data[USER_SOURCE] = source.key
    if await user_type_filter(context, source) is None:
        context.user_data.pop(USER_TYPE_FILTER, None)
    await _refresh_menu(query, sources, source)
    await send_response(update, context, response=_selection_message(source))


def _selection_message(source: PriceSource) -> str:
    note = '' if source.latest_file() else f'\nЭтот прайс ещё не сформирован. {source.how_to_make}.'
    return f'Поиск будет идти по: <b>{html.escape(source.title)}</b>{note}'


async def _refresh_menu(query: CallbackQuery, sources: tuple[PriceSource, ...], current: PriceSource) -> None:
    message = query.message
    if isinstance(message, Message):
        keyboard = _source_keyboard(sources, current)
        if message.reply_markup != keyboard:
            await query.edit_message_text(_menu_title(current), parse_mode=ParseMode.HTML, reply_markup=keyboard)


def _menu_title(current: PriceSource) -> str:
    return f'Сейчас поиск идёт по: <b>{html.escape(current.title)}</b>\nВыберите прайс для поиска:'


def _source_keyboard(sources: tuple[PriceSource, ...], current: PriceSource) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([[_source_button(source, current)] for source in sources])


def _source_button(source: PriceSource, current: PriceSource) -> InlineKeyboardButton:
    """Кнопка прайса: текущий отмечен, рядом — файл, по которому идёт поиск."""
    path = source.latest_file()
    mark = '✅ ' if source == current else ''
    state = f': {path.name}' if path else ' (не сформирован)'
    return InlineKeyboardButton(f'{mark}{source.title}{state}', callback_data=f'{CALLBACK_PREFIX}{source.key}')
