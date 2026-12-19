# -*- coding: utf-8 -*-
"""郑航课表 -> iCalendar。

用法:
    python -m zua_kb.main --demo                    # 用假数据生成示例 ics
    python -m zua_kb.main --dump docs/table.html    # 抓课表页并存下来（调试用）
    python -m zua_kb.main --out docs/schedule.ics   # 正常生成

环境变量:
    ZUA_USER / ZUA_PASS       学号、密码
    ZUA_TERM_START            第 1 周周一的日期，如 2026-08-31
    ZUA_BASE                  默认 http://jwglxt.zua.edu.cn
"""

import argparse
import hashlib
import json
import os
import sys
from datetime import date, datetime

from . import eams
from .ics import build_ics
from .parser import Course, parse_course_table, parse_exam_table
from .render import render_html

EXTRAS_FILE = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "extras.json"
)
CONTENT_STATE = os.path.join(os.path.dirname(EXTRAS_FILE), ".content_state.json")
EXAMS_CACHE = os.path.join(os.path.dirname(EXTRAS_FILE), ".exams_cache.json")


def content_updated(courses, exams=()):
    """课表内容没变就沿用上次的时间戳，避免每次跑都改页面、都产生提交。"""
    rows = {
        json.dumps(
            [c.name, c.weekday, list(c.slots), sorted(c.weeks), c.teacher, c.room, c.kind],
            ensure_ascii=False,
            sort_keys=True,
        )
        for c in courses
    }
    for e in exams or ():
        rows.add(
            json.dumps(
                [
                    "EXAM",
                    e.get("name"), e.get("date"), e.get("startTime"), e.get("endTime"),
                    e.get("room"), e.get("seat"), e.get("category"), e.get("form"),
                    e.get("status"), e.get("note"), e.get("arranged"),
                ],
                ensure_ascii=False,
                sort_keys=True,
            )
        )
    sig_src = "\n".join(sorted(rows))
    sig = hashlib.sha1(sig_src.encode("utf-8")).hexdigest()

    prev = {}
    if os.path.exists(CONTENT_STATE):
        try:
            prev = json.load(open(CONTENT_STATE, encoding="utf-8"))
        except Exception:
            prev = {}

    if prev.get("sig") == sig and prev.get("updated"):
        return prev["updated"]

    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    try:
        with open(CONTENT_STATE, "w", encoding="utf-8") as f:
            json.dump({"sig": sig, "updated": now}, f, ensure_ascii=False)
    except Exception:
        pass
    return now


def load_gate():
    """gate.json 存在且 hash 合法时，页面加口令门。"""
    path = os.path.join(os.path.dirname(EXTRAS_FILE), "gate.json")
    if not os.path.exists(path):
        return None
    try:
        d = json.load(open(path, encoding="utf-8"))
    except Exception as e:
        print("gate.json 解析失败：%s" % e, file=sys.stderr)
        return None
    h = (d.get("hash") or "").strip().lower()
    if len(h) != 64:
        return None
    return {"hash": h, "hint": d.get("hint", "")}


def load_extras():
    """手工补充的课（比如物理实验），每次抓取后合并进来，不会被覆盖。"""
    if not os.path.exists(EXTRAS_FILE):
        return []
    try:
        data = json.load(open(EXTRAS_FILE, encoding="utf-8-sig"))
    except Exception as e:
        print("extras.json 解析失败：%s" % e, file=sys.stderr)
        return []
    out = []
    for item in data:
        try:
            out.append(
                Course(
                    name=item["name"],
                    weekday=int(item["weekday"]),
                    slots=(int(item["slots"][0]), int(item["slots"][1])),
                    weeks=frozenset(int(w) for w in item.get("weeks", [])),
                    teacher=item.get("teacher", ""),
                    room=item.get("room", ""),
                    note=item.get("note", ""),
                    kind=item.get("kind", ""),
                )
            )
        except Exception as e:
            print("extras.json 有一条记录不对：%s" % e, file=sys.stderr)
    return out


def load_exam_cache():
    if not os.path.exists(EXAMS_CACHE):
        return []
    try:
        data = json.load(open(EXAMS_CACHE, encoding="utf-8-sig"))
        return data if isinstance(data, list) else []
    except Exception:
        return []


def save_exam_cache(exams):
    try:
        with open(EXAMS_CACHE, "w", encoding="utf-8") as f:
            json.dump(exams, f, ensure_ascii=False, indent=1)
    except Exception:
        pass


def load_dotenv(path=".env"):
    """极简 .env 读取：KEY=VALUE，支持 # 注释。"""
    if not os.path.exists(path):
        return
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def demo_courses():
    return [
        Course("高等数学", 1, (1, 2), frozenset(range(1, 17)), "张老师", "05A101"),
        Course("大学英语", 2, (3, 4), frozenset(range(1, 17)), "李老师", "05B203"),
        Course("数据结构", 3, (5, 6), frozenset(range(1, 9)) | frozenset(range(10, 17)), "王老师", "06C305"),
        Course("体育", 4, (7, 8), frozenset(range(1, 17)), "刘老师", "东操场"),
        Course("马克思主义基本原理", 5, (9, 10), frozenset([1, 3, 5, 7, 9, 11, 13, 15]), "陈老师", "07A201"),
    ]


def main(argv=None):
    load_dotenv()
    ap = argparse.ArgumentParser()
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--dump", metavar="PATH", help="保存课表页 HTML 到指定文件")
    ap.add_argument("--out", default="docs/schedule.ics")
    ap.add_argument("--term-start", default=os.environ.get("ZUA_TERM_START", ""))
    ap.add_argument("--cal-name", default="郑航课表")
    args = ap.parse_args(argv)

    if args.demo:
        courses = demo_courses()
        exams = []
        term = date.fromisoformat(args.term_start) if args.term_start else date(2026, 8, 31)
    else:
        user = os.environ.get("ZUA_USER", "")
        pwd = os.environ.get("ZUA_PASS", "")
        if not user or not pwd:
            print("缺少 ZUA_USER / ZUA_PASS 环境变量", file=sys.stderr)
            return 2
        base = os.environ.get("ZUA_BASE", eams.BASE)
        s = eams.new_session()
        try:
            eams.login(s, user, pwd, base=base)
            html = eams.fetch_course_table(s, base=base)
        except eams.LoginError as e:
            print("登录/抓取失败：%s" % e, file=sys.stderr)
            return 1

        if args.dump:
            os.makedirs(os.path.dirname(args.dump) or ".", exist_ok=True)
            with open(args.dump, "w", encoding="utf-8") as f:
                f.write(html)
            print("已保存课表页：%s（%d 字节）" % (args.dump, len(html)))

        courses = parse_course_table(html)
        if not courses:
            print("没有解析出任何课程，页面结构可能和金智默认布局不同。", file=sys.stderr)
            print("请加 --dump 保存 HTML 后反馈。", file=sys.stderr)
            return 3
        if not args.term_start:
            print("缺少 ZUA_TERM_START（第 1 周周一的日期）", file=sys.stderr)
            return 2
        term = date.fromisoformat(args.term_start)

        exams = []
        try:
            exam_html = eams.fetch_exam_table(s, base=base)
            exams = parse_exam_table(exam_html, term_start=term)
            save_exam_cache(exams)
            print("考试：共 %d 条，已安排 %d 条" % (
                len(exams), len([e for e in exams if e.get("arranged")])))
        except Exception as e:
            print("考试抓取失败：%s" % e, file=sys.stderr)
            exams = load_exam_cache()
            if exams:
                print("沿用上次缓存的考试数据（%d 条）" % len(exams), file=sys.stderr)

    courses = courses + load_extras()

    text = build_ics(courses, term, cal_name=args.cal_name, exams=exams)
    out = args.out
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    with open(out, "w", encoding="utf-8", newline="") as f:
        f.write(text)

    html_out = os.path.join(os.path.dirname(out) or ".", "index.html")
    with open(html_out, "w", encoding="utf-8") as f:
        f.write(
            render_html(
                courses, term, title=args.cal_name,
                gate=load_gate(), updated=content_updated(courses, exams),
                exams=exams,
            )
        )
    print("已生成 %s：%d 门课，%d 字节" % (out, len(courses), len(text.encode("utf-8"))))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
