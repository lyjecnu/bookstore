import logging
import os
import sqlite3 as sqlite
import threading
import pymongo

class Store:
    database: None

    def __init__(self, db_path):
        #self.database = os.path.join(db_path, "be.db")
        self.mongo_client = pymongo.MongoClient("mongodb://localhost:27017/")
        self.db = self.mongo_client['bookstore']
        self.init_tables()

    def init_tables(self):
        try:

            self.db.user.create_index("user_id", unique=True)
            self.db.user_store.create_index("store_id", unique=True)
            self.db.store.create_index(["store_id", "book_id"], unique=True)
            self.db.new_order.create_index("order_id", unique=True)
            self.db.new_order.create_index(["order_id",'store_id'],unique=True)
            self.db.new_order_detail.create_index(['order_id','book_id'],unique=True)
            self.db.new_order_detail.create_index('order_id', unique=True)
            self.db.book.create_index('id',unique=True)
            self.db.new_order.create_index('user_id')
            self.db.new_order_detail.create_index('user_id')


        except pymongo.errors.PyMongoError as e:
            logging.error(e)




    def get_db_conn(self) -> pymongo.database.Database:
        return self.db


database_instance: Store = None
# global variable for database sync
init_completed_event = threading.Event()


def init_database(db_path):
    global database_instance
    database_instance = Store(db_path)


def get_db_conn():
    global database_instance
    return database_instance.get_db_conn()
