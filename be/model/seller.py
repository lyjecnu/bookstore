import logging
import sqlite3 as sqlite
from be.model import error
from be.model import db_conn
import pymongo
from pymongo.errors import PyMongoError


class Seller(db_conn.DBConn):
    def __init__(self):
        db_conn.DBConn.__init__(self)


    def add_book(
        self,
        user_id: str,
        store_id: str,
        book_id: str,
        book_json_str: str,
        stock_level: int,
    ):
        try:
            if not self.user_id_exist(user_id):
                return error.error_non_exist_user_id(user_id)
            if not self.store_id_exist(store_id):
                return error.error_non_exist_store_id(store_id)
            if self.book_id_exist(store_id, book_id):
                return error.error_exist_book_id(book_id)

            '''
            self.conn.execute(
                "INSERT into store(store_id, book_id, book_info, stock_level)"
                "VALUES (?, ?, ?, ?)",
                (store_id, book_id, book_json_str, stock_level),
            )
            self.conn.commit()
            '''
            self.conn.store.insert_one({'store_id':store_id,'book_id':book_id,'book_info':book_json_str,'stock_level':stock_level})
        except PyMongoError as e:
            return 528, "{}".format(str(e))
        except Exception as e:
            return 530, "{}".format(str(e))
        return 200, "ok"


    def add_stock_level(
        self, user_id: str, store_id: str, book_id: str, add_stock_level: int
    ):

        try:
            if not self.user_id_exist(user_id):
                return error.error_non_exist_user_id(user_id)
            if not self.store_id_exist(store_id):
                return error.error_non_exist_store_id(store_id)
            if not self.book_id_exist(store_id, book_id):
                return error.error_non_exist_book_id(book_id)

            result = self.conn.store.update_one(
                {"store_id": store_id, "book_id": book_id},
                {"$inc": {"stock_level": add_stock_level}}
            )
            if result.matched_count == 0:
                # 可选：如果业务要求必须存在该书籍才允许更新，可返回错误
                # 这里原 SQLite 逻辑未检查 rowcount，所以默认不检查
                pass
        except PyMongoError as e:
            return 528, "{}".format(str(e))
        except Exception as e:
            return 530, "{}".format(str(e))
        return 200, "ok"

        '''
                    self.conn.execute(
                "UPDATE store SET stock_level = stock_level + ? "
                "WHERE store_id = ? AND book_id = ?",
                (add_stock_level, store_id, book_id),
            )
            self.conn.commit()
        except sqlite.Error as e:
            return 528, "{}".format(str(e))
        except BaseException as e:
            return 530, "{}".format(str(e))
        return 200, "ok"
        '''


    def create_store(self, user_id: str, store_id: str) -> (int, str):
        try:
            if not self.user_id_exist(user_id):
                return error.error_non_exist_user_id(user_id)
            if self.store_id_exist(store_id):
                return error.error_exist_store_id(store_id)

            self.conn.user_store.insert_one({
                "store_id": store_id,
                "user_id": user_id
            })

        except PyMongoError as e:
            return 528, "{}".format(str(e))
        except Exception as e:
            return 530, "{}".format(str(e))


        return 200, "ok"

        '''
            self.conn.execute(
                "INSERT into user_store(store_id, user_id)" "VALUES (?, ?)",
                (store_id, user_id),
            )
            self.conn.commit()
        except sqlite.Error as e:
            return 528, "{}".format(str(e))
        except BaseException as e:
            return 530, "{}".format(str(e))
        return 200, "ok"
        '''


    #modified
    #更新订单状态
    def update_order_status(self, order_id:str):
        try:
            result = self.conn.new_order.find_one({'order_id': order_id},{"_id":0,"order_id":1,"status":1})
            if result is None:
                return error.error_invalid_order_id(order_id)
            status = result['status']
            if status <= 1 or status >= 4:
                return error.error_order_status_fault(order_id,status)

            elif status == 2 or status == 3:
                result = self.conn['new_order'].update_one({
                    'order_id':order_id
                },{
                    '$inc':{'status':1}
                })

                if result.modified_count == 0:
                    return error.error_invalid_order_id(order_id)
                else:
                    return 200,'ok'

            else:
                return error.error_order_status_fault(order_id, status)
        except PyMongoError as e:
            logging.info("528, {}".format(str(e)))
            return 528, "{}".format(str(e))

        except BaseException as e:
            logging.info("530, {}".format(str(e)))
            return 530, "{}".format(str(e))

