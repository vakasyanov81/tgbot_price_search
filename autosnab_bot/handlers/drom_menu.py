"""Подменю отправки прайсов на Дром в /pf."""

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import ContextTypes

from autosnab_bot.handlers.pf_callbacks import CALLBACK_PREFIX
from autosnab_bot.services import priceformation
from autosnab_bot.services.priceformation_output import drom_report
from autosnab_bot.services.response import send_response
from autosnab_bot.services.validate_user import validate_admin

LABEL = 'Отправить прайс на дром'
OPEN = f'{CALLBACK_PREFIX}drom'
_CHOICES = {
    f'{OPEN}:tire': ('Отправить прайс Автошины', 'tire'),
    f'{OPEN}:akb': ('Отправить прайс Аккумуляторы', 'akb'),
    f'{OPEN}:all': ('Отправить все прайсы', 'all'),
}
_SEND_MENU = InlineKeyboardMarkup(
    [
        [
            InlineKeyboardButton(
                label,
                callback_data=callback,
            )
        ]
        for callback, (label, _) in _CHOICES.items()
    ]
)


@validate_admin
async def show_menu(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await send_response(update, context, response=LABEL, keyboard=_SEND_MENU)


@validate_admin
async def send_selection(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    if query is None or query.data not in _CHOICES:
        return
    if priceformation.is_busy():
        await send_response(update, context, response='Уже выполняется другая команда, дождитесь её завершения')
        return
    _, selection = _CHOICES[query.data]
    outcome = await priceformation.send_drom_prices(selection)
    await send_response(update, context, response=drom_report(outcome))


def is_selection(callback: str) -> bool:
    return callback in _CHOICES
