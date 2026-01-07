import os
from dotenv import load_dotenv

load_dotenv()

# Discord Bot Token
DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")

# Server/Channel IDs (환경변수 또는 직접 설정)
GUILD_ID = int(os.getenv("GUILD_ID", "0"))
FORUM_CHANNEL_ID = int(os.getenv("FORUM_CHANNEL_ID", "0"))  # 연구실 일정 포럼
PROJECT_CATEGORY_ID = int(os.getenv("PROJECT_CATEGORY_ID", "0"))  # 과제 카테고리
ARCHIVE_CATEGORY_ID = int(os.getenv("ARCHIVE_CATEGORY_ID", "0"))  # 과제-아카이브 카테고리
CONTROL_CHANNEL_ID = int(os.getenv("CONTROL_CHANNEL_ID", "0"))  # 관리 채널
TASK_TABLE_CHANNEL_ID = int(os.getenv("TASK_TABLE_CHANNEL_ID", "0"))  # 참여 과제 및 업무 채널
DEADLINE_TABLE_CHANNEL_ID = int(os.getenv("DEADLINE_TABLE_CHANNEL_ID", "0"))  # 개인 마감 기한 채널
DUE_TABLE_CHANNEL_ID = int(os.getenv("DUE_TABLE_CHANNEL_ID", "0"))  # 진행중 과제 채널
BACKUP_CHANNEL_ID = int(os.getenv("BACKUP_CHANNEL_ID", "0"))  # 봇-백업 채널

# Tag names
ACTIVE_TAG_NAME = "진행중"
CLOSED_TAG_NAME = "종료"

# Database
DATABASE_PATH = os.getenv("DATABASE_PATH", "bot.db")
