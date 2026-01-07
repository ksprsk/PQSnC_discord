import discord
from discord.ext import commands

import config
import database


class Events(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_guild_channel_update(self, before, after):
        """과제 채널 카테고리 이동 감지"""
        if not isinstance(after, discord.TextChannel):
            return

        was_project = before.category_id == config.PROJECT_CATEGORY_ID
        is_project = after.category_id == config.PROJECT_CATEGORY_ID

        # 과제 카테고리 출입 시 테이블 갱신
        if was_project != is_project:
            table_cog = self.bot.get_cog("TableViews")
            if table_cog:
                await table_cog.update_task_table()

    @commands.Cog.listener()
    async def on_guild_channel_delete(self, channel):
        """과제 채널 삭제 감지"""
        if not isinstance(channel, discord.TextChannel):
            return

        if channel.category_id != config.PROJECT_CATEGORY_ID:
            return

        # 추적 메시지 삭제
        await database.delete_tracked_message("project_embed", str(channel.id))

        # 테이블 업데이트
        table_cog = self.bot.get_cog("TableViews")
        if table_cog:
            await table_cog.update_task_table()

    @commands.Cog.listener()
    async def on_thread_delete(self, thread):
        """일정 포스트 삭제 감지"""
        if thread.parent_id != config.FORUM_CHANNEL_ID:
            return

        # 추적 메시지 삭제
        await database.delete_tracked_message("schedule_embed", str(thread.id))

        # 테이블 업데이트
        table_cog = self.bot.get_cog("TableViews")
        if table_cog:
            await table_cog.update_deadline_table()
            await table_cog.update_due_table()

    @commands.Cog.listener()
    async def on_thread_update(self, before, after):
        """일정 포스트 태그 변경 감지 (진행중↔종료)"""
        if after.parent_id != config.FORUM_CHANNEL_ID:
            return

        # 태그 변경 확인
        before_tags = set(t.name for t in before.applied_tags)
        after_tags = set(t.name for t in after.applied_tags)

        active_changed = (
            (config.ACTIVE_TAG_NAME in before_tags) != (config.ACTIVE_TAG_NAME in after_tags)
        )

        if active_changed:
            table_cog = self.bot.get_cog("TableViews")
            if table_cog:
                await table_cog.update_deadline_table()
                await table_cog.update_due_table()


async def setup(bot):
    await bot.add_cog(Events(bot))
