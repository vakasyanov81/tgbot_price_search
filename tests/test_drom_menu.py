import asyncio
from unittest.mock import patch

import pytest

from autosnab_bot.handlers import pf_menu
from autosnab_bot.services import priceformation, validate_user
from autosnab_bot.services.priceformation_cli import CommandResult
from tests.fakes import ALLOWED_USER, keyboard_labels, make_context, make_update
from tests.test_pf_menu import press


@pytest.fixture
def admin(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(validate_user, 'ADMIN_USER_IDS', {ALLOWED_USER})


@pytest.mark.usefixtures('admin')
def test_admin_menu_shows_drom_options(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(pf_menu, 'is_available', lambda: True)
    context = make_context()
    asyncio.run(pf_menu.priceformation_menu(make_update('/pf'), context))
    assert 'Отправить прайс на дром' in keyboard_labels(context.bot.sent[-1])
    asyncio.run(pf_menu.priceformation_action(make_update(callback_data='pf:drom'), context))
    assert keyboard_labels(context.bot.sent[-1]) == [
        'Отправить прайс Автошины',
        'Отправить прайс Аккумуляторы',
        'Отправить все прайсы',
    ]


@pytest.mark.parametrize('choice', ['tire', 'akb', 'all'])
@pytest.mark.usefixtures('admin')
def test_sends_selected_groups(choice: str) -> None:
    report = CommandResult(1, '{"deliveries": [{"message": "SMTP принял письмо"}, {"message": "Файл не найден"}]}')
    with patch.object(priceformation, 'run_command', return_value=report) as command:
        assert press(f'pf:drom:{choice}') == ['SMTP принял письмо\nФайл не найден']
    command.assert_awaited_once_with('send_drom_prices', choice, '--json')


@pytest.mark.usefixtures('admin')
def test_displays_cli_error() -> None:
    outcome = CommandResult(1, '{"error": {"message": "Укажите настройки <SMTP>"}}')
    with patch.object(priceformation, 'run_command', return_value=outcome):
        assert press('pf:drom:all') == ['Укажите настройки &lt;SMTP&gt;']


def test_admin_is_required_for_direct_callback(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(validate_user, 'ADMIN_USER_IDS', frozenset())
    with patch.object(priceformation, 'run_command') as send:
        assert press('pf:drom:all') == ['Эта команда доступна только администраторам.']
    send.assert_not_called()


@pytest.mark.usefixtures('admin')
def test_busy_blocks_drom_delivery(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(priceformation, 'is_busy', lambda: True)
    with patch.object(priceformation, 'run_command') as send:
        assert press('pf:drom:all') == ['Уже выполняется другая команда, дождитесь её завершения']
    send.assert_not_called()
