import io
from playwright.async_api import async_playwright


class TableRenderer:
    _browser = None
    _playwright = None

    @classmethod
    async def init(cls):
        """봇 시작 시 1회 호출 - 브라우저 초기화"""
        if cls._browser is None:
            cls._playwright = await async_playwright().start()
            cls._browser = await cls._playwright.chromium.launch()

    @classmethod
    async def close(cls):
        """봇 종료 시 호출"""
        if cls._browser:
            await cls._browser.close()
            cls._browser = None
        if cls._playwright:
            await cls._playwright.stop()
            cls._playwright = None

    @classmethod
    async def render(cls, html: str, width: int = 800) -> io.BytesIO:
        """HTML → PNG BytesIO"""
        if cls._browser is None:
            await cls.init()

        page = await cls._browser.new_page(viewport={"width": width, "height": 100})
        await page.set_content(html)

        # 콘텐츠 높이에 맞게 조절
        height = await page.evaluate("document.body.scrollHeight")
        await page.set_viewport_size({"width": width, "height": height + 20})

        screenshot = await page.screenshot(type="png")
        await page.close()

        buffer = io.BytesIO(screenshot)
        buffer.seek(0)
        return buffer


# CSS 스타일
TABLE_CSS = """
@import url('https://fonts.googleapis.com/css2?family=Nanum+Gothic&display=swap');

body {
    background: #ffffff;
    padding: 20px;
    margin: 0;
}
h1 {
    color: #333;
    font-family: 'Nanum Gothic', sans-serif;
    font-size: 20px;
    margin-bottom: 16px;
}
table {
    width: 100%;
    border-collapse: collapse;
    font-family: 'Nanum Gothic', sans-serif;
    font-size: 14px;
    border: 1px solid #ccc;
}
th {
    background: #f0f0f0;
    color: #333;
    padding: 10px 12px;
    text-align: left;
    border-bottom: 2px solid #ccc;
}
td {
    background: #ffffff;
    color: #333;
    padding: 8px 12px;
    vertical-align: top;
    border-bottom: 1px solid #ddd;
}
/* 열 폭 */
.col-name { width: 80px; }
.col-project { width: 120px; }
.col-task { width: auto; }
.col-deadline { width: auto; }

/* 사람 구분선 */
tr.person-start td {
    border-top: 1px solid #ccc;
}
tr.person-start.first td {
    border-top: none;
}

/* 진행중 과제 테이블용 */
table.due-table { table-layout: fixed; }
.due-table .col-deadline { width: 100px; }
"""


def build_task_table_html(members_data: list, title: str = "참여 과제 및 업무") -> str:
    """
    members_data: [{"name": "강태훈", "projects": [...], "tasks": [...]}, ...]
    """
    rows_html = []

    for member in members_data:
        name = member["name"]
        projects = member.get("projects", [])
        tasks = member.get("tasks", [])

        # 셀 내 줄내림
        projects_str = "<br>".join(projects) if projects else "-"
        tasks_str = "<br>".join(tasks) if tasks else "-"

        rows_html.append(f'''
        <tr>
            <td>{name}</td>
            <td>{projects_str}</td>
            <td>{tasks_str}</td>
        </tr>
        ''')

    return f'''<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <style>{TABLE_CSS}</style>
</head>
<body>
    <h1>{title}</h1>
    <table>
        <thead>
            <tr>
                <th class="col-name">이름</th>
                <th class="col-project">과제</th>
                <th class="col-task">업무</th>
            </tr>
        </thead>
        <tbody>
            {"".join(rows_html)}
        </tbody>
    </table>
</body>
</html>'''


def build_deadline_table_html(members_data: list, title: str = "개인 마감 기한") -> str:
    """
    members_data: [{"name": "강태훈", "deadlines": [...]}, ...]
    """
    rows_html = []

    for member in members_data:
        name = member["name"]
        deadlines = member.get("deadlines", [])

        # 셀 내 줄내림
        deadlines_str = "<br>".join(deadlines) if deadlines else "-"

        rows_html.append(f'''
        <tr>
            <td>{name}</td>
            <td>{deadlines_str}</td>
        </tr>
        ''')

    return f'''<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <style>{TABLE_CSS}</style>
</head>
<body>
    <h1>{title}</h1>
    <table>
        <thead>
            <tr>
                <th class="col-name">이름</th>
                <th class="col-deadline">마감 항목</th>
            </tr>
        </thead>
        <tbody>
            {"".join(rows_html)}
        </tbody>
    </table>
</body>
</html>'''


def build_due_table_html(projects: list, title: str = "📋 진행중 과제") -> str:
    """
    projects: [{"name": "과제명", "assignees": "담당자", "deadline": "기한"}, ...]
    """
    rows_html = []

    for project in projects:
        name = project.get("name", "-")
        assignees = project.get("assignees", "-")
        deadline = project.get("deadline", "-")

        rows_html.append(f'''
        <tr>
            <td>{name}</td>
            <td>{assignees}</td>
            <td>{deadline}</td>
        </tr>
        ''')

    return f'''<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <style>{TABLE_CSS}</style>
</head>
<body>
    <h1>{title}</h1>
    <table class="due-table">
        <thead>
            <tr>
                <th>과제명</th>
                <th>담당자</th>
                <th class="col-deadline">마감기간</th>
            </tr>
        </thead>
        <tbody>
            {"".join(rows_html)}
        </tbody>
    </table>
</body>
</html>'''
