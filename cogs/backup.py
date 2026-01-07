import json
import logging
from datetime import datetime

import discord
from discord.ext import commands

import config
import database

logger = logging.getLogger(__name__)


class Backup(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.backup_message = None

    async def get_backup_channel(self):
        """백업 채널 가져오기"""
        if not config.BACKUP_CHANNEL_ID:
            return None
        return self.bot.get_channel(config.BACKUP_CHANNEL_ID)

    async def find_backup_message(self):
        """백업 채널에서 봇의 메시지 찾기"""
        channel = await self.get_backup_channel()
        if not channel:
            return None

        async for msg in channel.history(limit=10):
            if msg.author == self.bot.user:
                return msg
        return None

    async def sync_backup(self):
        """DB 데이터를 백업 채널에 동기화"""
        channel = await self.get_backup_channel()
        if not channel:
            logger.warning("백업 채널이 설정되지 않았습니다.")
            return

        # 백업 데이터 생성
        data = await database.get_backup_data()
        data["updated_at"] = datetime.now().isoformat()

        json_content = json.dumps(data, ensure_ascii=False, indent=2)
        content = f"```json\n{json_content}\n```"

        # 메시지 길이 체크 (Discord 제한: 2000자)
        if len(content) > 2000:
            # 압축 버전
            json_content = json.dumps(data, ensure_ascii=False)
            content = f"```json\n{json_content}\n```"

        if len(content) > 2000:
            logger.error("백업 데이터가 너무 큽니다.")
            return

        # 기존 메시지 찾기 또는 새로 생성
        if not self.backup_message:
            self.backup_message = await self.find_backup_message()

        try:
            if self.backup_message:
                await self.backup_message.edit(content=content)
            else:
                self.backup_message = await channel.send(content)
            logger.info("백업 동기화 완료")
        except discord.Forbidden:
            logger.error("백업 채널 쓰기 권한 없음")
        except Exception as e:
            logger.error(f"백업 실패: {e}")

    async def restore_from_backup_channel(self) -> bool:
        """백업 채널에서 데이터 복구"""
        message = await self.find_backup_message()
        if not message:
            logger.info("백업 메시지 없음")
            return False

        try:
            # JSON 파싱
            content = message.content
            json_text = content.strip("```json\n").strip("\n```")
            data = json.loads(json_text)

            # DB에 복구
            await database.restore_from_backup(data)
            logger.info(f"백업 복구 완료: {data.get('updated_at', 'unknown')}")
            return True
        except json.JSONDecodeError as e:
            logger.error(f"백업 JSON 파싱 실패: {e}")
            return False
        except Exception as e:
            logger.error(f"백업 복구 실패: {e}")
            return False

    async def try_restore_if_empty(self):
        """DB가 비어있으면 백업에서 복구 시도"""
        if await database.is_db_empty():
            logger.info("DB가 비어있음, 백업에서 복구 시도...")
            return await self.restore_from_backup_channel()
        return False


async def setup(bot):
    await bot.add_cog(Backup(bot))
