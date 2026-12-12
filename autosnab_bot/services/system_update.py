"""Обновление бота: git pull с субмодулями и перезапуск тем же способом, которым бот запущен."""

import asyncio
from asyncio.subprocess import PIPE, STDOUT
from dataclasses import dataclass

from autosnab_bot import config

REPO_DIR = config.BASE_DIR.parent
BOT_PID = REPO_DIR / 'bot.pid'
SERVICE_NAME = 'autosnab-bot.service'
GIT_PULL: tuple[str, ...] = ('git', 'pull', '--ff-only')
GIT_SUBMODULES: tuple[str, ...] = ('git', 'submodule', 'update', '--init', '--recursive')
# systemd-run выносит перезапуск в отдельный юнит: иначе systemctl наследует cgroup бота и гибнет вместе с ним
SYSTEMD_RESTART: tuple[str, ...] = (
    'systemd-run',
    '--user',
    '--collect',
    '--unit=autosnab-bot-restart',
    'systemctl',
    '--user',
    'restart',
    SERVICE_NAME,
)
# Запуск через `just start` (nohup): перезапускаем detached-хелпером, иначе `just stop`
# убьёт процесс, который сам же должен выполнить `just start`.
# Внешний bash сразу завершается, поэтому хелпер переходит к init и не попадает под
# `pkill -TERM -P <pid бота>` из рецепта stop.
RESTART_DELAY = 3
JUST_RESTART: tuple[str, ...] = (
    'bash',
    '-c',
    f'nohup setsid bash -c "sleep {RESTART_DELAY}; exec just restart" >> bot.log 2>&1 < /dev/null &',
)


@dataclass(frozen=True)
class StepResult:
    command: str
    ok: bool
    output: str


async def _run(command: tuple[str, ...]) -> StepResult:
    process = await asyncio.create_subprocess_exec(*command, cwd=REPO_DIR, stdout=PIPE, stderr=STDOUT)
    stdout, _ = await process.communicate()
    output = stdout.decode(errors='replace').strip()
    return StepResult(' '.join(command), process.returncode == 0, output)


async def update_code() -> list[StepResult]:
    pull = await _run(GIT_PULL)
    if not pull.ok:
        return [pull]
    return [pull, await _run(GIT_SUBMODULES)]


async def restart_service() -> StepResult:
    if config.UNDER_SYSTEMD:
        return await _run(SYSTEMD_RESTART)
    if BOT_PID.is_file():
        return await _run(JUST_RESTART)
    return StepResult(
        'restart',
        ok=False,
        output='Бот запущен не через just и не как systemd-сервис: перезапустите его вручную',
    )
