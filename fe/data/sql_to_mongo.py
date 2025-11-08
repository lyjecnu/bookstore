
from lxml import etree
import sqlite3
import re
import requests
import random
import time
import logging
import pymongo
import random

database = "book_lx.db"
mongo_uri = "mongodb://localhost:27017/"
mongo_db_name = 'bookstore'
table_name = 'book'
conn = sqlite3.connect(database)
cursor = conn.cursor()

'''
# 查看表结构
cursor.execute("PRAGMA table_info(book)")
columns = cursor.fetchall()
for col in columns:
    print(col)  # 输出：(cid, name, type, notnull, dflt_value, pk)
'''

mongo_client = pymongo.MongoClient(mongo_uri)
mongo_db = mongo_client[mongo_db_name]
mongo_db['book'].delete_many({})
mongo_db['new_order'].delete_many({})
mongo_db['new_order_detail'].delete_many({})
mongo_db['store'].delete_many({})
mongo_db['user'].delete_many({})
mongo_db['user_store'].delete_many({})



cursor.execute("""
    DELETE FROM book
    WHERE id NOT IN (
        SELECT id FROM book
        ORDER BY id
        LIMIT 100
    )
""")

# 提交更改
conn.commit()
conn.close()



sqlite_conn = sqlite3.connect('book_lx.db')
sqlite_conn.row_factory = sqlite3.Row  # 使结果可通过列名访问
cursor = sqlite_conn.cursor()

# 2. 从 SQLite 表 book 中读取所有数据（最多100条，已清理）
cursor.execute("SELECT * FROM book")
rows = cursor.fetchall()
print(len(rows))

# 3. 转换为字典列表（便于插入 MongoDB）
books = []
for row in rows:
    book_dict = dict(row)
    books.append(book_dict)

sqlite_conn.close()  # 关闭 SQLite 连接


if books:
    result = mongo_db['book'].insert_many(books)
    print(f"成功插入 {len(result.inserted_ids)} 条记录到 MongoDB")
else:
    print("没有数据可插入")

# 6. 关闭 MongoDB 连接（可选，pymongo 通常自动管理）
mongo_client.close()

print("✅ 所有数据已成功导入 MongoDB！")