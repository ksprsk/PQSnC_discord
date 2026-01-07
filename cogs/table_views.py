import logging

import discord
from discord.ext import commands
from discord import ui
from collections import defaultdict

import config
import database
from utils import safe_edit_or_create
from table_renderer import TableRenderer, build_task_table_html, build_deadline_table_html, build_due_table_html

logger = logging.getLogger(__name__)


class TaskTableView(ui.View):
    def __init__(self, bot):
        super().__init__(timeout=None)
        self.bot = bot

    @ui.button(label="업무 추가", style=discord.ButtonStyle.success, emoji="➕", custom_id="task_add")
    async def add_task(self, interaction: discord.Interaction, button: ui.Button):
        cog = self.bot.get_cog("PersonalTasks")
        if cog:
            await cog.show_task_add_modal(interaction)

    @ui.button(label="업무 수정", style=discord.ButtonStyle.secondary, emoji="✏️", custom_id="task_edit")
    async def edit_task(self, interaction: discord.Interaction, button: ui.Button):
        cog = self.bot.get_cog("PersonalTasks")
        if cog:
            await cog.show_task_edit_select(interaction)

    @ui.button(label="업무 삭제", style=discord.ButtonStyle.danger, emoji="🗑️", custom_id="task_delete")
    async def delete_task(self, interaction: discord.Interaction, button: ui.Button):
        cog = self.bot.get_cog("PersonalTasks")
        if cog:
            await cog.show_task_delete_select(interaction)


class DeadlineTableView(ui.View):
    def __init__(self, bot):
        super().__init__(timeout=None)
        self.bot = bot

    @ui.button(label="마감 추가", style=discord.ButtonStyle.success, emoji="➕", custom_id="deadline_add")
    async def add_deadline(self, interaction: discord.Interaction, button: ui.Button):
        cog = self.bot.get_cog("PersonalTasks")
        if cog:
            await cog.show_deadline_add_modal(interaction)

    @ui.button(label="마감 수정", style=discord.ButtonStyle.secondary, emoji="✏️", custom_id="deadline_edit")
    async def edit_deadline(self, interaction: discord.Interaction, button: ui.Button):
        cog = self.bot.get_cog("PersonalTasks")
        if cog:
            await cog.show_deadline_edit_select(interaction)

    @ui.button(label="마감 삭제", style=discord.ButtonStyle.danger, emoji="🗑️", custom_id="deadline_delete")
    async def delete_deadline(self, interaction: discord.Interaction, button: ui.Button):
        cog = self.bot.get_cog("PersonalTasks")
        if cog:
            await cog.show_deadline_delete_select(interaction)


def parse_assignees(text: str) -> list[str]:
    """담당자 텍스트를 파싱하여 이름 리스트 반환 (쉼표 또는 띄어쓰기 구분)"""
    if "," in text:
        # 쉼표 구분
        names = [name.strip() for name in text.split(",")]
    else:
        # 띄어쓰기 구분
        names = text.split()
    # 빈 문자열 제거
    return [name for name in names if name]


class TableViews(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    async def get_project_data(self) -> dict:
        """과제 채널에서 담당자 정보 수집"""
        guild = self.bot.get_guild(config.GUILD_ID)
        if not guild:
            return {}

        category = guild.get_channel(config.PROJECT_CATEGORY_ID)
        if not category:
            return {}

        user_projects = defaultdict(list)

        for channel in category.channels:
            if not isinstance(channel, discord.TextChannel):
                continue

            tracked = await database.get_tracked_message("project_embed", str(channel.id))
            if not tracked:
                continue

            try:
                msg = await channel.fetch_message(int(tracked["message_id"]))
                if msg.embeds:
                    for field in msg.embeds[0].fields:
                        if field.name == "담당자":
                            for name in parse_assignees(field.value):
                                user_projects[name].append(channel.name)
            except discord.NotFound:
                continue

        return dict(user_projects)

    async def get_schedule_data(self) -> dict:
        """일정 포럼에서 진행중 일정 수집"""
        guild = self.bot.get_guild(config.GUILD_ID)
        if not guild:
            return {}

        forum = guild.get_channel(config.FORUM_CHANNEL_ID)
        if not forum or not isinstance(forum, discord.ForumChannel):
            return {}

        active_tag = discord.utils.get(forum.available_tags, name=config.ACTIVE_TAG_NAME)
        user_schedules = defaultdict(list)

        async for thread in forum.archived_threads(limit=100):
            await self._process_schedule_thread(thread, active_tag, user_schedules)

        for thread in forum.threads:
            await self._process_schedule_thread(thread, active_tag, user_schedules)

        return dict(user_schedules)

    async def _process_schedule_thread(self, thread, active_tag, user_schedules):
        if active_tag and active_tag not in thread.applied_tags:
            return

        tracked = await database.get_tracked_message("schedule_embed", str(thread.id))
        if not tracked:
            return

        try:
            msg = await thread.fetch_message(int(tracked["message_id"]))
            if msg.embeds:
                embed = msg.embeds[0]
                deadline = ""
                assignees_text = ""
                # embed title에서 순수 제목 추출 (📅 제목)
                title = embed.title.replace("📅 ", "") if embed.title else thread.name

                for field in embed.fields:
                    if field.name == "기한":
                        deadline = field.value
                    elif field.name == "담당자":
                        assignees_text = field.value

                for name in parse_assignees(assignees_text):
                    user_schedules[name].append(f"{title}({deadline})")
        except discord.NotFound:
            pass

    async def update_task_table(self):
        """참여 과제 및 업무 테이블 업데이트 (이미지)"""
        try:
            # 데이터 수집
            project_data = await self.get_project_data()
            personal_tasks = await database.get_personal_tasks()

            # 유저별 개인 업무 정리
            user_tasks = defaultdict(list)
            for task in personal_tasks:
                user_tasks[task["user_id"]].append(task["title"])

            # 모든 유저 수집
            all_users = sorted(set(project_data.keys()) | set(user_tasks.keys()))

            view = TaskTableView(self.bot)

            if not all_users:
                embed = discord.Embed(
                    title="📋 참여 과제 및 업무",
                    description="데이터가 없습니다.",
                    color=discord.Color.blue()
                )
                await safe_edit_or_create(
                    self.bot,
                    config.TASK_TABLE_CHANNEL_ID,
                    "task_table",
                    embeds=embed,
                    view=view
                )
            else:
                # members_data 구성
                members_data = []
                for name in all_users:
                    projects = project_data.get(name, [])
                    tasks = user_tasks.get(name, [])
                    members_data.append({
                        "name": name,
                        "projects": projects,
                        "tasks": tasks
                    })

                # HTML 생성 및 렌더링
                html = build_task_table_html(members_data, "📋 참여 과제 및 업무")
                buffer = await TableRenderer.render(html)
                file = discord.File(buffer, filename="task_table.png")

                await safe_edit_or_create(
                    self.bot,
                    config.TASK_TABLE_CHANNEL_ID,
                    "task_table",
                    view=view,
                    file=file
                )
        except Exception as e:
            logger.error(f"테이블 업데이트 실패: {e}")

    async def update_deadline_table(self):
        """개인 마감 기한 테이블 업데이트 (이미지)"""
        try:
            # 데이터 수집
            schedule_data = await self.get_schedule_data()
            personal_deadlines = await database.get_personal_deadlines()

            # 유저별 개인 마감 정리
            user_deadlines = defaultdict(list)
            for dl in personal_deadlines:
                user_deadlines[dl["user_id"]].append(f"{dl['title']}({dl['deadline']})")

            # 모든 유저 수집
            all_users = sorted(set(schedule_data.keys()) | set(user_deadlines.keys()))

            view = DeadlineTableView(self.bot)

            if not all_users:
                embed = discord.Embed(
                    title="📅 개인 마감 기한",
                    description="데이터가 없습니다.",
                    color=discord.Color.green()
                )
                await safe_edit_or_create(
                    self.bot,
                    config.DEADLINE_TABLE_CHANNEL_ID,
                    "deadline_table",
                    embeds=embed,
                    view=view
                )
            else:
                # members_data 구성
                members_data = []
                for name in all_users:
                    schedules = schedule_data.get(name, [])
                    deadlines = user_deadlines.get(name, [])
                    all_items = schedules + deadlines
                    members_data.append({
                        "name": name,
                        "deadlines": all_items
                    })

                # HTML 생성 및 렌더링
                html = build_deadline_table_html(members_data, "📅 개인 마감 기한")
                buffer = await TableRenderer.render(html)
                file = discord.File(buffer, filename="deadline_table.png")

                await safe_edit_or_create(
                    self.bot,
                    config.DEADLINE_TABLE_CHANNEL_ID,
                    "deadline_table",
                    view=view,
                    file=file
                )
        except Exception as e:
            logger.error(f"마감 테이블 업데이트 실패: {e}")

    async def get_active_projects(self) -> list:
        """진행중 포스트에서 과제 정보 수집 (과제 중심)"""
        guild = self.bot.get_guild(config.GUILD_ID)
        if not guild:
            return []

        forum = guild.get_channel(config.FORUM_CHANNEL_ID)
        if not forum or not isinstance(forum, discord.ForumChannel):
            return []

        active_tag = discord.utils.get(forum.available_tags, name=config.ACTIVE_TAG_NAME)
        projects = []

        async def process_thread(thread):
            if active_tag and active_tag not in thread.applied_tags:
                return None

            tracked = await database.get_tracked_message("schedule_embed", str(thread.id))
            if not tracked:
                return None

            try:
                msg = await thread.fetch_message(int(tracked["message_id"]))
                if msg.embeds:
                    embed = msg.embeds[0]
                    title = embed.title.replace("📅 ", "") if embed.title else thread.name
                    deadline = ""
                    assignees = ""

                    for field in embed.fields:
                        if field.name == "기한":
                            deadline = field.value
                        elif field.name == "담당자":
                            assignees = field.value

                    return {
                        "name": title,
                        "assignees": assignees or "-",
                        "deadline": deadline or "-"
                    }
            except discord.NotFound:
                pass
            return None

        # 아카이브된 스레드
        async for thread in forum.archived_threads(limit=100):
            result = await process_thread(thread)
            if result:
                projects.append(result)

        # 활성 스레드
        for thread in forum.threads:
            result = await process_thread(thread)
            if result:
                projects.append(result)

        return projects

    async def update_due_table(self):
        """진행중 과제 테이블 업데이트 (이미지)"""
        try:
            projects = await self.get_active_projects()

            if not projects:
                embed = discord.Embed(
                    title="📋 진행중 과제",
                    description="진행중인 과제가 없습니다.",
                    color=discord.Color.orange()
                )
                await safe_edit_or_create(
                    self.bot,
                    config.DUE_TABLE_CHANNEL_ID,
                    "due_table",
                    embeds=embed
                )
            else:
                html = build_due_table_html(projects, "📋 진행중 과제")
                buffer = await TableRenderer.render(html)
                file = discord.File(buffer, filename="due_table.png")

                await safe_edit_or_create(
                    self.bot,
                    config.DUE_TABLE_CHANNEL_ID,
                    "due_table",
                    file=file
                )
        except Exception as e:
            logger.error(f"과제 테이블 업데이트 실패: {e}")

    async def setup_tables(self):
        """테이블 초기 설정"""
        await self.update_task_table()
        await self.update_deadline_table()
        await self.update_due_table()

    @commands.Cog.listener()
    async def on_ready(self):
        self.bot.add_view(TaskTableView(self.bot))
        self.bot.add_view(DeadlineTableView(self.bot))


async def setup(bot):
    await bot.add_cog(TableViews(bot))
