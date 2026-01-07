import asyncio
import logging

import discord
from discord.ext import commands

from config import DISCORD_TOKEN, GUILD_ID
import database
from table_renderer import TableRenderer

# 로깅 설정
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger(__name__)

# Bot intents 설정
intents = discord.Intents.default()
intents.message_content = True
intents.guilds = True
intents.members = True

# Bot 인스턴스 생성
bot = commands.Bot(command_prefix="!", intents=intents)

# 로드할 Cog 목록
COGS = [
    "cogs.control_panel",
    "cogs.personal_tasks",
    "cogs.table_views",
    "cogs.events",
    "cogs.backup",
    "cogs.scanner",
]


@bot.event
async def on_ready():
    """봇이 준비되었을 때 실행"""
    logger.info(f"{bot.user} 로그인 완료!")
    logger.info(f"서버 {len(bot.guilds)}개에 연결됨")

    # TableRenderer 초기화
    await TableRenderer.init()
    logger.info("TableRenderer 초기화 완료")

    await asyncio.sleep(1)  # Cog 로드 대기

    # 1. DB가 비어있으면 백업에서 복구 시도
    backup_cog = bot.get_cog("Backup")
    if backup_cog:
        restored = await backup_cog.try_restore_if_empty()
        if restored:
            logger.info("백업에서 데이터 복구됨")

    # 2. 재스캔 (메시지 ID 복구)
    scanner_cog = bot.get_cog("Scanner")
    if scanner_cog:
        await scanner_cog.rescan_all()

    # 3. 컨트롤 패널 설정
    control_panel = bot.get_cog("ControlPanel")
    if control_panel:
        await control_panel.setup_control_panel()

    # 4. 테이블 설정
    table_views = bot.get_cog("TableViews")
    if table_views:
        await table_views.setup_tables()

    # 5. 백업 동기화
    if backup_cog:
        await backup_cog.sync_backup()

    logger.info("초기화 완료!")


@bot.event
async def on_disconnect():
    """봇 연결 해제 시 백업"""
    backup_cog = bot.get_cog("Backup")
    if backup_cog:
        try:
            await backup_cog.sync_backup()
            logger.info("종료 전 백업 완료")
        except Exception as e:
            logger.error(f"종료 전 백업 실패: {e}")


@bot.command(name="ping")
async def ping(ctx):
    """연결 테스트 명령어"""
    await ctx.send(f"Pong! {round(bot.latency * 1000)}ms")


@bot.command(name="sync")
@commands.is_owner()
async def sync_commands(ctx):
    """슬래시 명령어 동기화 (봇 소유자만)"""
    if GUILD_ID:
        guild = discord.Object(id=GUILD_ID)
        bot.tree.copy_global_to(guild=guild)
        await bot.tree.sync(guild=guild)
    else:
        await bot.tree.sync()
    await ctx.send("명령어 동기화 완료!")


@bot.command(name="refresh")
async def refresh_tables(ctx):
    """테이블 새로고침"""
    table_views = bot.get_cog("TableViews")
    if table_views:
        await table_views.update_task_table()
        await table_views.update_deadline_table()
        await table_views.update_due_table()
        await ctx.send("테이블 새로고침 완료!")
    else:
        await ctx.send("TableViews Cog을 찾을 수 없습니다.")


@bot.command(name="backup")
async def manual_backup(ctx):
    """수동 백업"""
    backup_cog = bot.get_cog("Backup")
    if backup_cog:
        await backup_cog.sync_backup()
        await ctx.send("백업 완료!")
    else:
        await ctx.send("Backup Cog을 찾을 수 없습니다.")


@bot.command(name="rescan")
@commands.is_owner()
async def manual_rescan(ctx):
    """수동 재스캔 (봇 소유자만)"""
    scanner_cog = bot.get_cog("Scanner")
    if scanner_cog:
        await scanner_cog.rescan_all()
        await ctx.send("재스캔 완료!")
    else:
        await ctx.send("Scanner Cog을 찾을 수 없습니다.")


async def main():
    try:
        async with bot:
            # 데이터베이스 초기화
            await database.init_db()

            # Cog 로드
            for cog in COGS:
                try:
                    await bot.load_extension(cog)
                    logger.info(f"Loaded: {cog}")
                except Exception as e:
                    logger.error(f"Failed to load {cog}: {e}")

            await bot.start(DISCORD_TOKEN)
    finally:
        # TableRenderer 정리
        await TableRenderer.close()
        logger.info("TableRenderer 종료")


if __name__ == "__main__":
    if not DISCORD_TOKEN:
        logger.error("오류: DISCORD_TOKEN이 설정되지 않았습니다.")
        logger.error(".env 파일을 생성하고 토큰을 설정해주세요.")
        exit(1)

    asyncio.run(main())
