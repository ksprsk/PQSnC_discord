# Discord 연구실 관리 봇 명세서

---

## 1. 채널 구조

```
연구실 일정(카테고리)
└── 연구실 일정(포럼)
    ├── [포스트] 논문제출 (진행중/종료 태그)
    ├── [포스트] 학회등록
    └── ...

과제(카테고리)
├── 프로젝트X(채널)
├── 프로젝트Y(채널)
└── ...

과제-아카이브(카테고리)
├── 완료-프로젝트Z(채널)
└── ...

담당 목록(카테고리)
├── 관리(채널)
├── 참여 과제 및 업무(채널)
└── 개인 마감 기한(채널)
```

---

## 2. 데이터 소스

| 소스 | 위치 | 구성 요소 | 비고 |
|------|------|-----------|------|
| 연구실 일정 | 포럼 포스트 | 제목, 기한, 담당자(복수) | 진행중/종료 태그 |
| 과제 | 카테고리 내 채널 | 제목, 담당자(복수) | 아카이브 카테고리 제외 |
| 개인 업무 (기한 X) | 봇 DB | 제목, 담당자 | |
| 개인 마감 (기한 O) | 봇 DB | 제목, 기한, 담당자 | |

---

## 3. 집계 뷰

### 참여 과제 및 업무 채널

단일 Embed, 전체 인원 테이블:

```
┌──────────────────────────────────────────────────┐
│ 📋 참여 과제 및 업무                              │
├──────────┬─────────────────┬────────────────────┤
│ 이름     │ 참여 과제        │ 개인 업무          │
├──────────┼─────────────────┼────────────────────┤
│ @UserA   │ 프로젝트X, Y    │ 자료정리           │
│ @UserB   │ 프로젝트X       │ 회의록, 발표준비   │
│ @UserC   │ 프로젝트Z       │ -                  │
└──────────┴─────────────────┴────────────────────┘
[➕ 업무 추가] [✏️ 업무 수정] [🗑️ 업무 삭제]
```

- 데이터 출처: 과제 채널 담당자 + 봇 DB 개인 업무
- 버튼 클릭 시 본인 것만 조작 가능

### 개인 마감 기한 채널

단일 Embed, 전체 인원 테이블:

```
┌──────────────────────────────────────────────────┐
│ 📅 개인 마감 기한                                 │
├──────────┬──────────────────────────────────────┤
│ 이름     │ 항목                                  │
├──────────┼──────────────────────────────────────┤
│ @UserA   │ 논문제출(1/15), 학회등록(1/20)       │
│ @UserB   │ 세미나(1/18)                         │
│ @UserC   │ -                                    │
└──────────┴──────────────────────────────────────┘
[➕ 마감 추가] [✏️ 마감 수정] [🗑️ 마감 삭제]
```

- 데이터 출처: 연구실 일정 포럼 (진행중 태그만) + 봇 DB 개인 마감
- 버튼 클릭 시 본인 것만 조작 가능 (개인 마감만, 연구실 일정은 해당 포스트에서 수정)

---

## 4. 관리 채널

```
┌─────────────────────────────────────────┐
│ 🛠️ 연구실 관리                          │
│                                         │
│ 아래 버튼으로 과제/일정을 생성하세요.    │
└─────────────────────────────────────────┘
[📁 과제 생성] [📅 일정 생성]
```

---

## 5. 과제 채널 / 일정 포스트 내부

### 과제 채널 (봇이 생성한 첫 메시지)

```
┌─────────────────────────────────────────┐
│ 📁 프로젝트X                             │
│ 담당자: @UserA, @UserB                  │
└─────────────────────────────────────────┘
[✏️ 수정]
```

### 일정 포스트 (봇이 생성한 첫 메시지)

```
┌─────────────────────────────────────────┐
│ 📅 논문제출                              │
│ 기한: 2025-01-15                        │
│ 담당자: @UserA                          │
└─────────────────────────────────────────┘
[✏️ 수정]
```

---

## 6. 버튼 → Modal 흐름

### 과제 생성

```
[📁 과제 생성] 클릭
        ↓
┌─────────────────────────────┐
│ 과제 생성                    │
├─────────────────────────────┤
│ 제목: [____________]        │
│ 담당자: [____________]      │
│   (예: @UserA @UserB)       │
└─────────────────────────────┘
        ↓
봇이 과제 카테고리에 채널 생성
봇이 채널에 정보 Embed + 수정 버튼 메시지 생성
참여 과제 및 업무 테이블 자동 업데이트
```

### 일정 생성

```
[📅 일정 생성] 클릭
        ↓
┌─────────────────────────────┐
│ 일정 생성                    │
├─────────────────────────────┤
│ 제목: [____________]        │
│ 기한: [____________]        │
│   (예: 2025-01-15)          │
│ 담당자: [____________]      │
└─────────────────────────────┘
        ↓
봇이 연구실 일정 포럼에 포스트 생성 (진행중 태그)
봇이 포스트에 정보 Embed + 수정 버튼 메시지 생성
개인 마감 기한 테이블 자동 업데이트
```

### 과제/일정 수정

```
[✏️ 수정] 클릭
        ↓
Modal에 기존 값 채워진 상태로 표시
        ↓
수정 후 저장
        ↓
채널명/포스트 제목 변경
Embed 내용 업데이트
집계 테이블 자동 업데이트
```

### 개인 업무 추가/수정/삭제

```
[➕ 업무 추가] 클릭
        ↓
┌─────────────────────────────┐
│ 개인 업무 추가               │
├─────────────────────────────┤
│ 업무명: [____________]      │
└─────────────────────────────┘
        ↓
봇 DB에 저장 (담당자 = 버튼 클릭한 유저)
테이블 자동 업데이트
```

```
[✏️ 업무 수정] 클릭
        ↓
드롭다운: 본인 업무 목록에서 선택
        ↓
Modal에 기존 값 표시
        ↓
수정 후 저장
```

```
[🗑️ 업무 삭제] 클릭
        ↓
드롭다운: 본인 업무 목록에서 선택
        ↓
확인 후 삭제
```

### 개인 마감 추가/수정/삭제

업무와 동일한 흐름, 단 기한 필드 추가:

```
┌─────────────────────────────┐
│ 개인 마감 추가               │
├─────────────────────────────┤
│ 제목: [____________]        │
│ 기한: [____________]        │
└─────────────────────────────┘
```

---

## 7. 이벤트 리스닝 (discord.py)

| 이벤트 | 용도 |
|--------|------|
| `on_guild_channel_delete` | 과제 채널 삭제 감지 → 테이블 업데이트 |
| `on_thread_delete` | 일정 포스트 삭제 감지 → 테이블 업데이트 |
| `on_thread_update` | 일정 포스트 태그 변경 (진행중↔종료) 감지 |
| `on_ready` | 봇 시작 시 기존 데이터 스캔 및 테이블 초기화 |

---

## 8. 데이터 모델 (봇 DB)

### 개인 업무 테이블

| 필드 | 타입 | 설명 |
|------|------|------|
| id | INTEGER PK | |
| user_id | TEXT | Discord user ID |
| title | TEXT | 업무명 |
| created_at | TIMESTAMP | |

### 개인 마감 테이블

| 필드 | 타입 | 설명 |
|------|------|------|
| id | INTEGER PK | |
| user_id | TEXT | Discord user ID |
| title | TEXT | 마감명 |
| deadline | DATE | 기한 |
| created_at | TIMESTAMP | |

### 메시지 추적 테이블

| 필드 | 타입 | 설명 |
|------|------|------|
| id | INTEGER PK | |
| message_type | TEXT | 'project_embed', 'schedule_embed', 'task_table', 'deadline_table', 'control_panel' |
| channel_id | TEXT | 메시지가 있는 채널 |
| message_id | TEXT | 수정할 메시지 ID |

---

## 9. 필요한 봇 권한

- `Manage Channels` - 채널 생성
- `Send Messages` - 메시지 전송
- `Manage Messages` - 메시지 수정
- `Read Message History` - 기존 메시지 읽기
- `Create Public Threads` - 포럼 포스트 생성
- `Manage Threads` - 포스트 제목/태그 수정

---

## 10. 설정값 (config)

```python
GUILD_ID = ...
FORUM_CHANNEL_ID = ...           # 연구실 일정 포럼
PROJECT_CATEGORY_ID = ...        # 과제 카테고리
ARCHIVE_CATEGORY_ID = ...        # 과제-아카이브 카테고리
CONTROL_CHANNEL_ID = ...         # 관리 채널
TASK_TABLE_CHANNEL_ID = ...      # 참여 과제 및 업무 채널
DEADLINE_TABLE_CHANNEL_ID = ...  # 개인 마감 기한 채널

ACTIVE_TAG_NAME = "진행중"
CLOSED_TAG_NAME = "종료"
```

---
# 추가 기능 세부 명세

---

## 1. 부팅 시 재스캔

### 동작 시점
`on_ready` 이벤트에서 실행

### 스캔 대상

```
[과제 카테고리]
├── 각 채널에서 봇이 보낸 Embed 메시지 찾기
└── → messages 테이블에 message_id 저장

[연구실 일정 포럼]
├── "진행중" 태그 달린 포스트들
├── 각 포스트에서 봇이 보낸 Embed 메시지 찾기
└── → messages 테이블에 message_id 저장

[담당 목록 채널들]
├── 관리 채널 - 컨트롤 패널 메시지
├── 참여 과제 및 업무 - 테이블 메시지
├── 개인 마감 기한 - 테이블 메시지
└── → 각각 messages 테이블에 저장
```

### 로직

```python
async def rescan_all(bot):
    # 1. 기존 messages 테이블 비우기 (또는 검증 후 업데이트)
    
    # 2. 과제 채널들 스캔
    project_category = bot.get_channel(PROJECT_CATEGORY_ID)
    for channel in project_category.text_channels:
        async for msg in channel.history(limit=20):
            if msg.author == bot.user and msg.embeds:
                save_message_id("project_embed", channel.id, msg.id)
                break
    
    # 3. 포럼 포스트 스캔
    forum = bot.get_channel(FORUM_CHANNEL_ID)
    async for thread in forum.archived_threads():
        # 아카이브된 것도 체크
        pass
    for thread in forum.threads:
        if has_active_tag(thread):
            async for msg in thread.history(limit=20):
                if msg.author == bot.user and msg.embeds:
                    save_message_id("schedule_embed", thread.id, msg.id)
                    break
    
    # 4. 담당 목록 채널들 스캔
    for channel_id, msg_type in [
        (CONTROL_CHANNEL_ID, "control_panel"),
        (TASK_TABLE_CHANNEL_ID, "task_table"),
        (DEADLINE_TABLE_CHANNEL_ID, "deadline_table"),
    ]:
        channel = bot.get_channel(channel_id)
        async for msg in channel.history(limit=20):
            if msg.author == bot.user:
                save_message_id(msg_type, channel_id, msg.id)
                break
```

### 결과
- 봇이 어느 PC에서 켜져도 기존 메시지 추적 가능
- 메시지 edit이 정상 동작

---

## 2. 백업 채널 + JSON 덤프

### 채널 구조

```
담당 목록(카테고리)
├── 관리
├── 참여 과제 및 업무
├── 개인 마감 기한
└── 봇-백업 (새로 추가, 봇만 읽기/쓰기 권한)
```

### 권한 설정
- `@everyone`: 채널 보기 ❌
- `봇 역할`: 채널 보기 ✅, 메시지 보내기 ✅

### 저장 형식

봇이 이 채널에 **단일 메시지**를 유지하며 계속 edit:

```json
{
  "updated_at": "2025-01-07T12:34:56Z",
  "personal_tasks": [
    {"id": 1, "user_id": "123456789", "title": "자료정리"},
    {"id": 2, "user_id": "987654321", "title": "회의록"}
  ],
  "personal_deadlines": [
    {"id": 1, "user_id": "123456789", "title": "세미나", "deadline": "2025-01-15"},
    {"id": 2, "user_id": "987654321", "title": "발표", "deadline": "2025-01-20"}
  ]
}
```

### 동기화 시점

```python
async def sync_backup():
    # DB에서 현재 데이터 읽기
    tasks = get_all_personal_tasks()
    deadlines = get_all_personal_deadlines()
    
    # JSON 생성
    backup_data = {
        "updated_at": datetime.now().isoformat(),
        "personal_tasks": [task.to_dict() for task in tasks],
        "personal_deadlines": [dl.to_dict() for dl in deadlines]
    }
    
    # 백업 채널 메시지 업데이트
    await backup_message.edit(content=f"```json\n{json.dumps(backup_data, ensure_ascii=False, indent=2)}\n```")
```

**호출 시점**:
- 개인 업무/마감 추가/수정/삭제 후
- 봇 종료 시 (`on_disconnect`)
- 주기적 (선택, 예: 1시간마다)

### 복구 로직

```python
async def restore_from_backup(bot):
    backup_channel = bot.get_channel(BACKUP_CHANNEL_ID)
    
    async for msg in backup_channel.history(limit=1):
        if msg.author == bot.user:
            # JSON 파싱
            json_text = msg.content.strip("```json\n").strip("\n```")
            data = json.loads(json_text)
            
            # DB에 복원
            for task in data["personal_tasks"]:
                insert_personal_task(task)
            for deadline in data["personal_deadlines"]:
                insert_personal_deadline(deadline)
```

**호출 시점**: 부팅 시 DB가 비어있으면 자동 복구

---

## 3. 방어 코드

### 메시지 edit 래퍼

```python
async def safe_edit_or_create(channel_id: int, message_id: int, embed: discord.Embed, view: discord.ui.View = None):
    """
    메시지 edit 시도, 실패하면 새로 생성 후 DB 업데이트
    """
    channel = bot.get_channel(channel_id)
    
    try:
        message = await channel.fetch_message(message_id)
        await message.edit(embed=embed, view=view)
        return message
    except discord.NotFound:
        # 메시지 삭제됨 → 새로 생성
        message = await channel.send(embed=embed, view=view)
        update_message_id(channel_id, message.id)  # DB 업데이트
        return message
    except discord.Forbidden:
        # 권한 없음
        logging.error(f"권한 없음: {channel_id}")
        return None
```

### 채널/스레드 접근 래퍼

```python
async def safe_get_channel(channel_id: int):
    """
    채널 가져오기, 없으면 None + 로그
    """
    channel = bot.get_channel(channel_id)
    if channel is None:
        logging.warning(f"채널 없음: {channel_id}")
    return channel
```

### 적용 위치

| 파일 | 수정 내용 |
|------|-----------|
| `table_views.py` | 테이블 갱신 시 `safe_edit_or_create` 사용 |
| `control_panel.py` | 컨트롤 패널 갱신 시 적용 |
| `events.py` | 이벤트 핸들러에 try-except 추가 |

---

## 추가 필요한 설정

### .env에 추가

```dotenv
BACKUP_CHANNEL_ID=your_backup_channel_id
```

### 채널 생성

1. "담당 목록" 카테고리에 "봇-백업" 텍스트 채널 생성
2. 권한 설정:
   - `@everyone` → 채널 보기 끄기
   - 봇 역할 → 채널 보기/메시지 보내기 켜기
3. 채널 ID 복사 → `.env`에 추가

---
