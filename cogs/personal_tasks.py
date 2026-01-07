import discord
from discord.ext import commands
from discord import ui

import database


# 개인 업무 Modal
class TaskAddModal(ui.Modal, title="개인 업무 추가"):
    assignee = ui.TextInput(
        label="담당자",
        placeholder="이름을 입력하세요",
        required=True,
        max_length=50
    )
    task_title = ui.TextInput(
        label="업무명",
        placeholder="업무 내용을 입력하세요",
        required=True,
        max_length=100
    )

    def __init__(self, bot):
        super().__init__()
        self.bot = bot

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)

        await database.add_personal_task(self.assignee.value.strip(), self.task_title.value)

        table_cog = self.bot.get_cog("TableViews")
        if table_cog:
            await table_cog.update_task_table()

        # 백업 동기화
        backup_cog = self.bot.get_cog("Backup")
        if backup_cog:
            await backup_cog.sync_backup()

        await interaction.followup.send(f"업무가 추가되었습니다: {self.assignee.value} - {self.task_title.value}", ephemeral=True)


class TaskEditModal(ui.Modal, title="개인 업무 수정"):
    assignee = ui.TextInput(
        label="담당자",
        required=True,
        max_length=50
    )
    task_title = ui.TextInput(
        label="업무명",
        required=True,
        max_length=100
    )

    def __init__(self, bot, task_id: int, current_assignee: str, current_title: str):
        super().__init__()
        self.bot = bot
        self.task_id = task_id
        self.assignee.default = current_assignee
        self.task_title.default = current_title

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)

        await database.update_personal_task(self.task_id, self.assignee.value.strip(), self.task_title.value)

        table_cog = self.bot.get_cog("TableViews")
        if table_cog:
            await table_cog.update_task_table()

        backup_cog = self.bot.get_cog("Backup")
        if backup_cog:
            await backup_cog.sync_backup()

        await interaction.followup.send("업무가 수정되었습니다.", ephemeral=True)


# 개인 마감 Modal
class DeadlineAddModal(ui.Modal, title="개인 마감 추가"):
    assignee = ui.TextInput(
        label="담당자",
        placeholder="이름을 입력하세요",
        required=True,
        max_length=50
    )
    deadline_title = ui.TextInput(
        label="제목",
        placeholder="마감 항목을 입력하세요",
        required=True,
        max_length=100
    )
    deadline_date = ui.TextInput(
        label="기한",
        placeholder="YYYY-MM-DD (예: 2025-01-15)",
        required=True,
        max_length=10
    )

    def __init__(self, bot):
        super().__init__()
        self.bot = bot

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)

        await database.add_personal_deadline(
            self.assignee.value.strip(),
            self.deadline_title.value,
            self.deadline_date.value
        )

        table_cog = self.bot.get_cog("TableViews")
        if table_cog:
            await table_cog.update_deadline_table()

        backup_cog = self.bot.get_cog("Backup")
        if backup_cog:
            await backup_cog.sync_backup()

        await interaction.followup.send(f"마감이 추가되었습니다: {self.assignee.value} - {self.deadline_title.value} ({self.deadline_date.value})", ephemeral=True)


class DeadlineEditModal(ui.Modal, title="개인 마감 수정"):
    assignee = ui.TextInput(
        label="담당자",
        required=True,
        max_length=50
    )
    deadline_title = ui.TextInput(
        label="제목",
        required=True,
        max_length=100
    )
    deadline_date = ui.TextInput(
        label="기한",
        placeholder="YYYY-MM-DD",
        required=True,
        max_length=10
    )

    def __init__(self, bot, deadline_id: int, current_assignee: str, current_title: str, current_date: str):
        super().__init__()
        self.bot = bot
        self.deadline_id = deadline_id
        self.assignee.default = current_assignee
        self.deadline_title.default = current_title
        self.deadline_date.default = current_date

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)

        await database.update_personal_deadline(
            self.deadline_id,
            self.assignee.value.strip(),
            self.deadline_title.value,
            self.deadline_date.value
        )

        table_cog = self.bot.get_cog("TableViews")
        if table_cog:
            await table_cog.update_deadline_table()

        backup_cog = self.bot.get_cog("Backup")
        if backup_cog:
            await backup_cog.sync_backup()

        await interaction.followup.send("마감이 수정되었습니다.", ephemeral=True)


# Select Menus
class TaskSelectForEdit(ui.Select):
    def __init__(self, bot, tasks: list):
        self.bot = bot
        self.tasks = {str(t["id"]): t for t in tasks}
        options = [
            discord.SelectOption(
                label=f"{t['user_id']}: {t['title']}"[:100],
                value=str(t["id"])
            )
            for t in tasks[:25]
        ]
        super().__init__(placeholder="수정할 업무 선택", options=options)

    async def callback(self, interaction: discord.Interaction):
        task = self.tasks[self.values[0]]
        modal = TaskEditModal(self.bot, task["id"], task["user_id"], task["title"])
        await interaction.response.send_modal(modal)


class TaskSelectForDelete(ui.Select):
    def __init__(self, bot, tasks: list):
        self.bot = bot
        self.tasks = {str(t["id"]): t for t in tasks}
        options = [
            discord.SelectOption(
                label=f"{t['user_id']}: {t['title']}"[:100],
                value=str(t["id"])
            )
            for t in tasks[:25]
        ]
        super().__init__(placeholder="삭제할 업무 선택", options=options)

    async def callback(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)

        task_id = int(self.values[0])
        task = self.tasks[self.values[0]]
        await database.delete_personal_task(task_id)

        table_cog = self.bot.get_cog("TableViews")
        if table_cog:
            await table_cog.update_task_table()

        await interaction.followup.send(f"업무가 삭제되었습니다: {task['title']}", ephemeral=True)


class DeadlineSelectForEdit(ui.Select):
    def __init__(self, bot, deadlines: list):
        self.bot = bot
        self.deadlines = {str(d["id"]): d for d in deadlines}
        options = [
            discord.SelectOption(
                label=f"{d['user_id']}: {d['title']} ({d['deadline']})"[:100],
                value=str(d["id"])
            )
            for d in deadlines[:25]
        ]
        super().__init__(placeholder="수정할 마감 선택", options=options)

    async def callback(self, interaction: discord.Interaction):
        deadline = self.deadlines[self.values[0]]
        modal = DeadlineEditModal(
            self.bot,
            deadline["id"],
            deadline["user_id"],
            deadline["title"],
            deadline["deadline"]
        )
        await interaction.response.send_modal(modal)


class DeadlineSelectForDelete(ui.Select):
    def __init__(self, bot, deadlines: list):
        self.bot = bot
        self.deadlines = {str(d["id"]): d for d in deadlines}
        options = [
            discord.SelectOption(
                label=f"{d['user_id']}: {d['title']} ({d['deadline']})"[:100],
                value=str(d["id"])
            )
            for d in deadlines[:25]
        ]
        super().__init__(placeholder="삭제할 마감 선택", options=options)

    async def callback(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)

        deadline_id = int(self.values[0])
        deadline = self.deadlines[self.values[0]]
        await database.delete_personal_deadline(deadline_id)

        table_cog = self.bot.get_cog("TableViews")
        if table_cog:
            await table_cog.update_deadline_table()

        await interaction.followup.send(f"마감이 삭제되었습니다: {deadline['title']}", ephemeral=True)


class TaskSelectView(ui.View):
    def __init__(self, bot, tasks: list, mode: str):
        super().__init__(timeout=60)
        if mode == "edit":
            self.add_item(TaskSelectForEdit(bot, tasks))
        else:
            self.add_item(TaskSelectForDelete(bot, tasks))


class DeadlineSelectView(ui.View):
    def __init__(self, bot, deadlines: list, mode: str):
        super().__init__(timeout=60)
        if mode == "edit":
            self.add_item(DeadlineSelectForEdit(bot, deadlines))
        else:
            self.add_item(DeadlineSelectForDelete(bot, deadlines))


class PersonalTasks(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    async def show_task_add_modal(self, interaction: discord.Interaction):
        modal = TaskAddModal(self.bot)
        await interaction.response.send_modal(modal)

    async def show_task_edit_select(self, interaction: discord.Interaction):
        tasks = await database.get_personal_tasks()  # 전체 목록
        if not tasks:
            await interaction.response.send_message("수정할 업무가 없습니다.", ephemeral=True)
            return

        view = TaskSelectView(self.bot, tasks, "edit")
        await interaction.response.send_message("수정할 업무를 선택하세요:", view=view, ephemeral=True)

    async def show_task_delete_select(self, interaction: discord.Interaction):
        tasks = await database.get_personal_tasks()  # 전체 목록
        if not tasks:
            await interaction.response.send_message("삭제할 업무가 없습니다.", ephemeral=True)
            return

        view = TaskSelectView(self.bot, tasks, "delete")
        await interaction.response.send_message("삭제할 업무를 선택하세요:", view=view, ephemeral=True)

    async def show_deadline_add_modal(self, interaction: discord.Interaction):
        modal = DeadlineAddModal(self.bot)
        await interaction.response.send_modal(modal)

    async def show_deadline_edit_select(self, interaction: discord.Interaction):
        deadlines = await database.get_personal_deadlines()  # 전체 목록
        if not deadlines:
            await interaction.response.send_message("수정할 마감이 없습니다.", ephemeral=True)
            return

        view = DeadlineSelectView(self.bot, deadlines, "edit")
        await interaction.response.send_message("수정할 마감을 선택하세요:", view=view, ephemeral=True)

    async def show_deadline_delete_select(self, interaction: discord.Interaction):
        deadlines = await database.get_personal_deadlines()  # 전체 목록
        if not deadlines:
            await interaction.response.send_message("삭제할 마감이 없습니다.", ephemeral=True)
            return

        view = DeadlineSelectView(self.bot, deadlines, "delete")
        await interaction.response.send_message("삭제할 마감을 선택하세요:", view=view, ephemeral=True)


async def setup(bot):
    await bot.add_cog(PersonalTasks(bot))
