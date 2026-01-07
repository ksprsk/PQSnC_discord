import logging

import discord
from discord.ext import commands
from discord import ui

import config
import database
from utils import safe_edit_or_create

logger = logging.getLogger(__name__)


class ProjectCreateModal(ui.Modal, title="과제 생성"):
    project_title = ui.TextInput(
        label="제목",
        placeholder="프로젝트 이름을 입력하세요",
        required=True,
        max_length=100
    )
    assignees = ui.TextInput(
        label="담당자",
        placeholder="홍길동, 김철수 (쉼표로 구분)",
        required=True,
        max_length=500
    )

    def __init__(self, bot):
        super().__init__()
        self.bot = bot

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)

        guild = interaction.guild
        category = guild.get_channel(config.PROJECT_CATEGORY_ID)

        if not category:
            await interaction.followup.send("과제 카테고리를 찾을 수 없습니다.", ephemeral=True)
            return

        # 채널 생성
        channel = await guild.create_text_channel(
            name=self.project_title.value,
            category=category
        )

        # 정보 Embed 생성
        embed = discord.Embed(
            title=f"📁 {self.project_title.value}",
            color=discord.Color.blue()
        )
        embed.add_field(name="담당자", value=self.assignees.value, inline=False)

        view = ProjectEditView(self.bot)
        msg = await channel.send(embed=embed, view=view)

        # 메시지 추적 저장
        await database.save_tracked_message("project_embed", str(channel.id), str(msg.id))

        # 테이블 업데이트
        table_cog = self.bot.get_cog("TableViews")
        if table_cog:
            await table_cog.update_task_table()

        await interaction.followup.send(f"과제 채널이 생성되었습니다: {channel.mention}", ephemeral=True)


class ScheduleCreateModal(ui.Modal, title="일정 생성"):
    schedule_title = ui.TextInput(
        label="제목",
        placeholder="일정 이름을 입력하세요",
        required=True,
        max_length=100
    )
    deadline = ui.TextInput(
        label="기한",
        placeholder="YYYY-MM-DD (예: 2025-01-15)",
        required=True,
        max_length=10
    )
    assignees = ui.TextInput(
        label="담당자",
        placeholder="홍길동, 김철수 (쉼표로 구분)",
        required=True,
        max_length=500
    )

    def __init__(self, bot):
        super().__init__()
        self.bot = bot

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)

        guild = interaction.guild
        forum = guild.get_channel(config.FORUM_CHANNEL_ID)

        if not forum or not isinstance(forum, discord.ForumChannel):
            await interaction.followup.send("연구실 일정 포럼을 찾을 수 없습니다.", ephemeral=True)
            return

        # 진행중 태그 찾기
        active_tag = discord.utils.get(forum.available_tags, name=config.ACTIVE_TAG_NAME)

        # 정보 Embed 생성
        embed = discord.Embed(
            title=f"📅 {self.schedule_title.value}",
            color=discord.Color.green()
        )
        embed.add_field(name="기한", value=self.deadline.value, inline=True)
        embed.add_field(name="담당자", value=self.assignees.value, inline=False)

        # 포스트 생성 (제목에 기한 추가: [MM-DD] 제목)
        date_prefix = self.deadline.value[5:]  # YYYY-MM-DD -> MM-DD
        thread_name = f"[{date_prefix}] {self.schedule_title.value}"

        applied_tags = [active_tag] if active_tag else []
        thread, msg = await forum.create_thread(
            name=thread_name,
            embed=embed,
            applied_tags=applied_tags
        )

        # 수정 버튼 추가
        view = ScheduleEditView(self.bot)
        await msg.edit(view=view)

        # 메시지 추적 저장
        await database.save_tracked_message("schedule_embed", str(thread.id), str(msg.id))

        # 테이블 업데이트
        table_cog = self.bot.get_cog("TableViews")
        if table_cog:
            await table_cog.update_deadline_table()
            await table_cog.update_due_table()

        await interaction.followup.send(f"일정 포스트가 생성되었습니다: {thread.mention}", ephemeral=True)


class ProjectEditModal(ui.Modal, title="과제 수정"):
    project_title = ui.TextInput(
        label="제목",
        required=True,
        max_length=100
    )
    assignees = ui.TextInput(
        label="담당자",
        required=True,
        max_length=500
    )

    def __init__(self, bot, channel_id: int, current_title: str, current_assignees: str):
        super().__init__()
        self.bot = bot
        self.channel_id = channel_id
        self.project_title.default = current_title
        self.assignees.default = current_assignees

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)

        channel = interaction.guild.get_channel(self.channel_id)
        if not channel:
            await interaction.followup.send("채널을 찾을 수 없습니다.", ephemeral=True)
            return

        # 채널명 변경
        await channel.edit(name=self.project_title.value)

        # Embed 업데이트
        tracked = await database.get_tracked_message("project_embed", str(self.channel_id))
        if tracked:
            try:
                msg = await channel.fetch_message(int(tracked["message_id"]))
                embed = discord.Embed(
                    title=f"📁 {self.project_title.value}",
                    color=discord.Color.blue()
                )
                embed.add_field(name="담당자", value=self.assignees.value, inline=False)
                await msg.edit(embed=embed)
            except discord.NotFound:
                pass

        # 테이블 업데이트
        table_cog = self.bot.get_cog("TableViews")
        if table_cog:
            await table_cog.update_task_table()

        await interaction.followup.send("과제가 수정되었습니다.", ephemeral=True)


class ScheduleEditModal(ui.Modal, title="일정 수정"):
    schedule_title = ui.TextInput(
        label="제목",
        required=True,
        max_length=100
    )
    deadline = ui.TextInput(
        label="기한",
        placeholder="YYYY-MM-DD",
        required=True,
        max_length=10
    )
    assignees = ui.TextInput(
        label="담당자",
        required=True,
        max_length=500
    )

    def __init__(self, bot, thread_id: int, current_title: str, current_deadline: str, current_assignees: str):
        super().__init__()
        self.bot = bot
        self.thread_id = thread_id
        self.schedule_title.default = current_title
        self.deadline.default = current_deadline
        self.assignees.default = current_assignees

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)

        thread = interaction.guild.get_thread(self.thread_id)
        if not thread:
            await interaction.followup.send("포스트를 찾을 수 없습니다.", ephemeral=True)
            return

        # 포스트 제목 변경 (기한 포함: [MM-DD] 제목)
        date_prefix = self.deadline.value[5:]  # YYYY-MM-DD -> MM-DD
        thread_name = f"[{date_prefix}] {self.schedule_title.value}"
        await thread.edit(name=thread_name)

        # Embed 업데이트
        tracked = await database.get_tracked_message("schedule_embed", str(self.thread_id))
        if tracked:
            try:
                msg = await thread.fetch_message(int(tracked["message_id"]))
                embed = discord.Embed(
                    title=f"📅 {self.schedule_title.value}",
                    color=discord.Color.green()
                )
                embed.add_field(name="기한", value=self.deadline.value, inline=True)
                embed.add_field(name="담당자", value=self.assignees.value, inline=False)
                await msg.edit(embed=embed)
            except discord.NotFound:
                pass

        # 테이블 업데이트
        table_cog = self.bot.get_cog("TableViews")
        if table_cog:
            await table_cog.update_deadline_table()
            await table_cog.update_due_table()

        await interaction.followup.send("일정이 수정되었습니다.", ephemeral=True)


class ProjectEditView(ui.View):
    def __init__(self, bot):
        super().__init__(timeout=None)
        self.bot = bot

    @ui.button(label="수정", style=discord.ButtonStyle.secondary, emoji="✏️", custom_id="project_edit")
    async def edit_button(self, interaction: discord.Interaction, button: ui.Button):
        channel = interaction.channel
        channel_id = channel.id
        current_title = channel.name
        current_assignees = ""

        tracked = await database.get_tracked_message("project_embed", str(channel_id))
        if tracked:
            try:
                msg = await channel.fetch_message(int(tracked["message_id"]))
                if msg.embeds:
                    for field in msg.embeds[0].fields:
                        if field.name == "담당자":
                            current_assignees = field.value
            except discord.NotFound:
                pass

        modal = ProjectEditModal(self.bot, channel_id, current_title, current_assignees)
        await interaction.response.send_modal(modal)


class ScheduleEditView(ui.View):
    def __init__(self, bot):
        super().__init__(timeout=None)
        self.bot = bot

    @ui.button(label="수정", style=discord.ButtonStyle.secondary, emoji="✏️", custom_id="schedule_edit")
    async def edit_button(self, interaction: discord.Interaction, button: ui.Button):
        thread = interaction.channel  # 포럼 포스트 = 스레드
        thread_id = thread.id
        current_title = thread.name
        current_deadline = ""
        current_assignees = ""

        tracked = await database.get_tracked_message("schedule_embed", str(thread_id))
        if tracked:
            try:
                msg = await thread.fetch_message(int(tracked["message_id"]))
                if msg.embeds:
                    for field in msg.embeds[0].fields:
                        if field.name == "기한":
                            current_deadline = field.value
                        elif field.name == "담당자":
                            current_assignees = field.value
            except discord.NotFound:
                pass

        modal = ScheduleEditModal(self.bot, thread_id, current_title, current_deadline, current_assignees)
        await interaction.response.send_modal(modal)


class ControlPanelView(ui.View):
    def __init__(self, bot):
        super().__init__(timeout=None)
        self.bot = bot

    @ui.button(label="과제 생성", style=discord.ButtonStyle.primary, emoji="📁", custom_id="create_project")
    async def create_project(self, interaction: discord.Interaction, button: ui.Button):
        modal = ProjectCreateModal(self.bot)
        await interaction.response.send_modal(modal)

    @ui.button(label="일정 생성", style=discord.ButtonStyle.success, emoji="📅", custom_id="create_schedule")
    async def create_schedule(self, interaction: discord.Interaction, button: ui.Button):
        modal = ScheduleCreateModal(self.bot)
        await interaction.response.send_modal(modal)


class ControlPanel(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    async def setup_control_panel(self):
        """관리 채널에 컨트롤 패널 설정"""
        try:
            embed = discord.Embed(
                title="🛠️ 연구실 관리",
                description="아래 버튼으로 과제/일정을 생성하세요.",
                color=discord.Color.dark_grey()
            )
            view = ControlPanelView(self.bot)

            await safe_edit_or_create(
                self.bot,
                config.CONTROL_CHANNEL_ID,
                "control_panel",
                embed,
                view
            )
        except Exception as e:
            logger.error(f"컨트롤 패널 설정 실패: {e}")

    @commands.Cog.listener()
    async def on_ready(self):
        # Persistent views 등록
        self.bot.add_view(ControlPanelView(self.bot))
        self.bot.add_view(ProjectEditView(self.bot))
        self.bot.add_view(ScheduleEditView(self.bot))


async def setup(bot):
    await bot.add_cog(ControlPanel(bot))
