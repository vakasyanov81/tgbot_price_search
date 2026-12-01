import asyncio
from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import AsyncMock

import pytest
from telegram import Chat, Message

from autosnab_bot import handlers
from autosnab_bot.services.price_sources import PriceSource
from autosnab_bot.services.type_menu import USER_TYPE_FILTER
from tests.fakes import keyboard_labels, make_context, make_update

SEARCH_SOURCE = 'search_source'


@pytest.fixture(autouse=True)
def _only_drom_ready(monkeypatch: pytest.MonkeyPatch) -> None:
    def latest_file(source: PriceSource) -> Path | None:
        return Path('price_drom_akb_2026-11-17.xlsx') if source.key == 'drom' else None

    monkeypatch.setattr(PriceSource, 'latest_file', latest_file)


def test_choose_source_lists_prices() -> None:
    context = make_context()
    asyncio.run(handlers.choose_source(make_update('/source'), context))
    assert keyboard_labels(context.bot.sent[0]) == [
        '✅ Прайс для Дрома (АКБ): price_drom_akb_2026-11-17.xlsx',
        'Прайс для Дрома (шины) (не сформирован)',
        'Общий прайс (не сформирован)',
    ]


def test_set_source_remembers_choice() -> None:
    context = make_context()
    asyncio.run(handlers.set_source(make_update(callback_data='src:inner'), context))
    assert context.user_data == {SEARCH_SOURCE: 'inner'}
    assert 'ещё не сформирован' in context.bot.texts[0]


def test_set_source_ignores_unknown() -> None:
    context = make_context()
    asyncio.run(handlers.set_source(make_update(callback_data='src:nope'), context))
    asyncio.run(handlers.set_source(make_update(), context))
    assert not context.user_data
    assert not context.bot.sent


def test_switch_to_battery_price_replaces_tire_buttons_and_clears_filter() -> None:
    context = make_context({SEARCH_SOURCE: 'drom_tire', USER_TYPE_FILTER: 'Легковая шина'})
    asyncio.run(handlers.set_source(make_update(callback_data='src:drom'), context))
    assert context.user_data == {SEARCH_SOURCE: 'drom'}
    assert keyboard_labels(context.bot.sent[-1]) == ['✅ Все', 'Аккумулятор']


def test_selecting_source_updates_the_open_menu() -> None:
    context = make_context()
    asyncio.run(handlers.choose_source(make_update('/source'), context))
    menu = context.bot.sent[0]
    update = make_update(callback_data='src:inner')
    update.callback_query.message = Message(
        message_id=1,
        date=datetime.now(UTC),
        chat=Chat(1, 'private'),
        reply_markup=menu['reply_markup'],
    )
    redraw = AsyncMock()
    update.callback_query.edit_message_text = redraw

    asyncio.run(handlers.set_source(update, context))

    redraw.assert_awaited_once()
    assert 'Общий прайс' in redraw.call_args.args[0]
    labels = keyboard_labels(dict(redraw.call_args.kwargs))
    marked = [label for label in labels if label.startswith('✅ ')]
    assert marked == ['✅ Общий прайс (не сформирован)']
    assert '✅ Все' in keyboard_labels(context.bot.sent[-1])

    update.callback_query.message = Message(
        message_id=1,
        date=datetime.now(UTC),
        chat=Chat(1, 'private'),
        reply_markup=redraw.call_args.kwargs['reply_markup'],
    )
    asyncio.run(handlers.set_source(update, context))
    redraw.assert_awaited_once()
