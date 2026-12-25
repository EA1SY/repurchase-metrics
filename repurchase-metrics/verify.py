"""用 SQLite 独立核对 pandas 生成的结果，仅将购买记录载入内存。"""
import csv
import sqlite3
import sys
import pandas as pd
from analysis import ROOT, RESULT

with sqlite3.connect(':memory:') as db:
    db.execute('CREATE TABLE user_action(user_id INTEGER, item_category INTEGER, behavior_type INTEGER, time TEXT)')
    with open(sys.argv[1], encoding='utf-8-sig', newline='') as source:
        rows = csv.reader(source)
        header = next(rows)
        u, c, b, t = map(header.index, ['user_id', 'item_category', 'behavior_type', 'time'])
        db.executemany('INSERT INTO user_action VALUES (?, ?, ?, ?)',
                       ((r[u], r[c], r[b], r[t]) for r in rows if r[b] == '4'))
    print(db.execute('SELECT COUNT(*), MIN(time), MAX(time) FROM user_action').fetchone())
    sql = pd.read_sql_query((ROOT / 'analysis.sql').read_text(encoding='utf-8'), db)
    expected = pd.read_csv(RESULT)
    pd.testing.assert_frame_equal(sql, expected[sql.columns])
    print('SQL 与 pandas 的人数、比例、排名和百分点差均一致。')
