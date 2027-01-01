"""A shared shift notebook for a small workshop."""
import json
import sys
from pathlib import Path

BOOK = Path("book.json")
EXAMPLE = [
    {"bench": "青", "text": "釉薬は左の棚に置きました"},
    {"bench": "赤", "text": "工具は戻しました"},
    {"bench": "白", "text": "次は取っ手から"},
    {"bench": "青", "text": "今日は透明釉に変更しました"},
    {"bench": "赤", "text": "木箱は奥です"},
    {"bench": "白", "text": "棚板は二枚です"},
    {"bench": "赤", "text": "小箱は明日届きます"},
]


def main(args):
    rows = json.loads(BOOK.read_text(encoding="utf-8")) if BOOK.exists() else EXAMPLE.copy()
    if len(args) == 3 and args[0] == "add":
        rows.append({"bench": args[1], "text": args[2]})
        BOOK.write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")
        print("書き置きました")
    print("潮待ち  ─  工房の伝言")
    for row in rows[-3:][::-1]:
        print(f"{row['bench']}  {row['text']}")


if __name__ == "__main__":
    main(sys.argv[1:])
