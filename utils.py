import logging
import discord

import database

logger = logging.getLogger(__name__)


async def safe_get_channel(bot, channel_id: int):
    """채널 가져오기, 없으면 None + 로그"""
    channel = bot.get_channel(channel_id)
    if channel is None:
        logger.warning(f"채널 없음: {channel_id}")
    return channel


async def safe_fetch_message(channel, message_id: int):
    """메시지 가져오기, 없으면 None"""
    try:
        return await channel.fetch_message(message_id)
    except discord.NotFound:
        logger.warning(f"메시지 없음: {message_id} in {channel.id}")
        return None
    except discord.Forbidden:
        logger.error(f"권한 없음: {channel.id}")
        return None


async def safe_edit_or_create(
    bot,
    channel_id: int,
    message_type: str,
    embeds: list[discord.Embed] | discord.Embed = None,
    view: discord.ui.View = None,
    file: discord.File = None
):
    """
    메시지 edit 시도, 실패하면 새로 생성 후 DB 업데이트
    embeds는 리스트 또는 단일 Embed 모두 허용
    file은 이미지 등 첨부파일
    """
    channel = await safe_get_channel(bot, channel_id)
    if not channel:
        return None

    # 단일 embed를 리스트로 변환
    if embeds is not None and isinstance(embeds, discord.Embed):
        embeds = [embeds]

    # 기존 메시지 확인
    tracked = await database.get_tracked_message(message_type, str(channel_id))

    if tracked:
        try:
            message = await channel.fetch_message(int(tracked["message_id"]))
            kwargs = {"view": view}
            if embeds is not None:
                kwargs["embeds"] = embeds
            else:
                kwargs["embeds"] = []  # embed 제거
            if file is not None:
                kwargs["attachments"] = [file]
            else:
                kwargs["attachments"] = []
            await message.edit(**kwargs)
            return message
        except discord.NotFound:
            logger.info(f"메시지 삭제됨, 새로 생성: {message_type}")
        except discord.Forbidden:
            logger.error(f"메시지 수정 권한 없음: {channel_id}")
            return None

    # 새 메시지 생성
    try:
        kwargs = {"view": view}
        if embeds is not None:
            kwargs["embeds"] = embeds
        if file is not None:
            kwargs["file"] = file
        message = await channel.send(**kwargs)
        await database.save_tracked_message(message_type, str(channel_id), str(message.id))
        return message
    except discord.Forbidden:
        logger.error(f"메시지 전송 권한 없음: {channel_id}")
        return None


async def safe_edit_message(message, embed: discord.Embed = None, view: discord.ui.View = None, content: str = None):
    """메시지 수정, 실패 시 로그"""
    try:
        kwargs = {}
        if embed is not None:
            kwargs["embed"] = embed
        if view is not None:
            kwargs["view"] = view
        if content is not None:
            kwargs["content"] = content
        await message.edit(**kwargs)
        return True
    except discord.NotFound:
        logger.warning(f"수정할 메시지 없음: {message.id}")
        return False
    except discord.Forbidden:
        logger.error(f"메시지 수정 권한 없음: {message.id}")
        return False
