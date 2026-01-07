import logging

import discord
from discord.ext import commands

import config
import database

logger = logging.getLogger(__name__)


class Scanner(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    async def rescan_all(self):
        """모든 채널/포스트 스캔하여 메시지 ID 복구"""
        logger.info("재스캔 시작...")

        # 기존 추적 메시지 초기화
        await database.clear_tracked_messages()

        # 1. 과제 채널 스캔
        await self._scan_project_channels()

        # 2. 포럼 포스트 스캔
        await self._scan_forum_posts()

        # 3. 담당 목록 채널 스캔
        await self._scan_management_channels()

        logger.info("재스캔 완료")

    async def _scan_project_channels(self):
        """과제 카테고리 채널들 스캔"""
        category = self.bot.get_channel(config.PROJECT_CATEGORY_ID)
        if not category:
            logger.warning("과제 카테고리를 찾을 수 없습니다.")
            return

        for channel in category.channels:
            if not isinstance(channel, discord.TextChannel):
                continue

            try:
                async for msg in channel.history(limit=20):
                    if msg.author == self.bot.user and msg.embeds:
                        await database.save_tracked_message(
                            "project_embed",
                            str(channel.id),
                            str(msg.id)
                        )
                        logger.debug(f"과제 채널 발견: {channel.name}")
                        break
            except discord.Forbidden:
                logger.warning(f"채널 접근 권한 없음: {channel.name}")

    async def _scan_forum_posts(self):
        """연구실 일정 포럼 포스트 스캔"""
        forum = self.bot.get_channel(config.FORUM_CHANNEL_ID)
        if not forum or not isinstance(forum, discord.ForumChannel):
            logger.warning("연구실 일정 포럼을 찾을 수 없습니다.")
            return

        # 활성 스레드
        for thread in forum.threads:
            await self._scan_thread(thread)

        # 아카이브된 스레드
        try:
            async for thread in forum.archived_threads(limit=100):
                await self._scan_thread(thread)
        except discord.Forbidden:
            logger.warning("아카이브 스레드 접근 권한 없음")

    async def _scan_thread(self, thread):
        """개별 스레드(포스트) 스캔"""
        try:
            async for msg in thread.history(limit=20):
                if msg.author == self.bot.user and msg.embeds:
                    await database.save_tracked_message(
                        "schedule_embed",
                        str(thread.id),
                        str(msg.id)
                    )
                    logger.debug(f"일정 포스트 발견: {thread.name}")
                    break
        except discord.Forbidden:
            logger.warning(f"스레드 접근 권한 없음: {thread.name}")

    async def _scan_management_channels(self):
        """담당 목록 채널들 스캔"""
        channels_to_scan = [
            (config.CONTROL_CHANNEL_ID, "control_panel"),
            (config.TASK_TABLE_CHANNEL_ID, "task_table"),
            (config.DEADLINE_TABLE_CHANNEL_ID, "deadline_table"),
            (config.DUE_TABLE_CHANNEL_ID, "due_table"),
            (config.BACKUP_CHANNEL_ID, "backup"),
        ]

        for channel_id, message_type in channels_to_scan:
            if not channel_id:
                continue

            channel = self.bot.get_channel(channel_id)
            if not channel:
                logger.warning(f"채널을 찾을 수 없음: {message_type}")
                continue

            try:
                async for msg in channel.history(limit=20):
                    if msg.author == self.bot.user:
                        await database.save_tracked_message(
                            message_type,
                            str(channel_id),
                            str(msg.id)
                        )
                        logger.debug(f"관리 메시지 발견: {message_type}")
                        break
            except discord.Forbidden:
                logger.warning(f"채널 접근 권한 없음: {message_type}")


async def setup(bot):
    await bot.add_cog(Scanner(bot))
