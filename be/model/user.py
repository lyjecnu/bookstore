import json
import uuid

import jwt
import time
import logging
import sqlite3 as sqlite

from flask import jsonify
from pymongo.errors import OperationFailure, PyMongoError

from be.model import error
from be.model import db_conn
import pymongo
from pymongo import errors

from fe import conf


# encode a json string like:
#   {
#       "user_id": [user name],
#       "terminal": [terminal code],
#       "timestamp": [ts]} to a JWT
#   }


def jwt_encode(user_id: str, terminal: str) -> str:
    encoded = jwt.encode(
        {"user_id": user_id, "terminal": terminal, "timestamp": time.time()},
        key=user_id,
        algorithm="HS256",
    )
    #return encoded.decode("utf-8")
    return encoded


# decode a JWT to a json string like:
#   {
#       "user_id": [user name],
#       "terminal": [terminal code],
#       "timestamp": [ts]} to a JWT
#   }
def jwt_decode(encoded_token, user_id: str) -> str:
    decoded = jwt.decode(encoded_token, key=user_id, algorithms="HS256")
    return decoded


class User(db_conn.DBConn):
    token_lifetime: int = 3600  # 3600 second

    def __init__(self):
        db_conn.DBConn.__init__(self)


    def __check_token(self, user_id, db_token, token) -> bool:
        try:
            if db_token != token:
                return False
            jwt_text = jwt_decode(encoded_token=token, user_id=user_id)
            ts = jwt_text["timestamp"]
            if ts is not None:
                now = time.time()
                if self.token_lifetime > now - ts >= 0:
                    return True
        except jwt.exceptions.InvalidSignatureError as e:
            logging.error(str(e))
            return False

    def register(self, user_id: str, password: str):
        try:
            terminal = "terminal_{}".format(str(time.time()))
            token = jwt_encode(user_id, terminal)
            self.conn.user.insert_one({
                "user_id": user_id,
                "password": password,
                "balance": 0,
                "token": token,
                "terminal": terminal
            })
        except errors.DuplicateKeyError:
            return error.error_exist_user_id(user_id)
        return 200, "ok"

        '''
                    self.conn.execute(
                "INSERT into user(user_id, password, balance, token, terminal) "
                "VALUES (?, ?, ?, ?, ?);",
                (user_id, password, 0, token, terminal),
            )
            self.conn.commit()
            
        except sqlite.Error:
            return error.error_exist_user_id(user_id)
        return 200, "ok"
        '''

    def check_token(self, user_id: str, token: str) -> (int, str):
        '''
        cursor = self.conn.execute("SELECT token from user where user_id=?", (user_id,))
        row = cursor.fetchone()
        if row is None:
            return error.error_authorization_fail()
        db_token = row[0]
        if not self.__check_token(user_id, db_token, token):
            return error.error_authorization_fail()
        return 200, "ok"
        '''

        user = self.conn.user.find_one({"user_id": user_id}, {"token": 1})
        if user is None:
            return error.error_authorization_fail()
        db_token = user.get("token")
        if not self.__check_token(user_id, db_token, token):
            return error.error_authorization_fail()
        return 200, "ok"


    def check_password(self, user_id: str, password: str) -> (int, str):
        '''
        cursor = self.conn.execute(
            "SELECT password from user where user_id=?", (user_id,)
        )
        row = cursor.fetchone()
        if row is None:
            return error.error_authorization_fail()

        if password != row[0]:
            return error.error_authorization_fail()

        return 200, "ok"
        '''

        user = self.conn.user.find_one({"user_id": user_id}, {"password": 1})
        if user is None:
            return error.error_authorization_fail()
        if password != user.get('password'):
            return error.error_authorization_fail()
        return 200, "ok"



    def login(self, user_id: str, password: str, terminal: str) -> (int, str, str):
        token = ""
        try:
            code, message = self.check_password(user_id, password)
            if code != 200:
                return code, message, ""

            token = jwt_encode(user_id, terminal)
            result = self.conn.user.update_one(
                {"user_id": user_id},
                {"$set": {"token": token, "terminal": terminal}}
            )
            if result.matched_count == 0:
                return error.error_authorization_fail() + ("",)
        except Exception as e:
            return 530, "{}".format(str(e)), ""
        return 200, "ok", token

        '''
                    cursor = self.conn.execute(
                "UPDATE user set token= ? , terminal = ? where user_id = ?",
                (token, terminal, user_id),
            )
            if cursor.rowcount == 0:
                return error.error_authorization_fail() + ("",)
            self.conn.commit()
        except sqlite.Error as e:
            return 528, "{}".format(str(e)), ""
        except BaseException as e:
            return 530, "{}".format(str(e)), ""
        return 200, "ok", token
        '''


    def logout(self, user_id: str, token: str) -> bool:
        try:
            code, message = self.check_token(user_id, token)
            if code != 200:
                return code, message

            terminal = "terminal_{}".format(str(time.time()))
            dummy_token = jwt_encode(user_id, terminal)
            result = self.conn.user.update_one(
                {"user_id": user_id},
                {"$set": {"token": token, "terminal": terminal}}
            )
            if result.matched_count == 0:
                return error.error_authorization_fail() + ("",)
            return 200, "ok"

        except OperationFailure as e:
            return 528, "{}".format(str(e)), ""
        except Exception as e:
            return 530, "{}".format(str(e)), ""

        '''
            cursor = self.conn.execute(
                "UPDATE user SET token = ?, terminal = ? WHERE user_id=?",
                (dummy_token, terminal, user_id),
            )
            if cursor.rowcount == 0:
                return error.error_authorization_fail()

            self.conn.commit()
        except sqlite.Error as e:
            return 528, "{}".format(str(e))
        except BaseException as e:
            return 530, "{}".format(str(e))
        return 200, "ok"
        '''


    def unregister(self, user_id: str, password: str) -> (int, str):
        try:
            code, message = self.check_password(user_id, password)
            if code != 200:
                return code, message

            result = self.conn.user.delete_one({"user_id": user_id})
            if result.deleted_count != 1:
                return error.error_authorization_fail()
        except Exception as e:
            return 530, "{}".format(str(e))
        return 200, "ok"

        '''
        cursor = self.conn.execute("DELETE from user where user_id=?", (user_id,))
        if cursor.rowcount == 1:
            self.conn.commit()
        else:
            return error.error_authorization_fail()
    except sqlite.Error as e:
        return 528, "{}".format(str(e))
    except BaseException as e:
        return 530, "{}".format(str(e))
    return 200, "ok"
        '''


    def change_password(
        self, user_id: str, old_password: str, new_password: str
    ) -> bool:
        try:
            code, message = self.check_password(user_id, old_password)
            if code != 200:
                return code, message

            terminal = "terminal_{}".format(str(time.time()))
            token = jwt_encode(user_id, terminal)
            result = self.conn.user.update_one(
                {"user_id": user_id},
                {"$set": {"password":new_password,"token": token, "terminal": terminal}}
            )
            if result.matched_count == 0:
                return error.error_authorization_fail() + ("",)
            return 200, "ok"

        except OperationFailure as e:
            return 528, "{}".format(str(e)), ""
        except Exception as e:
            return 530, "{}".format(str(e)), ""


        '''
            cursor = self.conn.execute(
                "UPDATE user set password = ?, token= ? , terminal = ? where user_id = ?",
                (new_password, token, terminal, user_id),
            )
            if cursor.rowcount == 0:
                return error.error_authorization_fail()

            self.conn.commit()
        except sqlite.Error as e:
            return 528, "{}".format(str(e))
        except BaseException as e:
            return 530, "{}".format(str(e))
        return 200, "ok"
        '''


    #找书
    def search(self,d: dict,global_search: bool,store_id:str,page:int):
        try:
            if page <= 0:
                return error.error_page_smaller_than_1()

            page_num = 20
            que = d
            allowed_keys = [
            '$and',
            'title' ,
            'author' ,
            'publisher' ,
            'original_title' ,
            'translator' ,
            'pub_year' ,
            'pages',
            'price',
            'currency_unit',
            'binding',
            'isbn',
            'author_intro',
            'book_intro',
            'content',
            'tags'
            ]

            #查看查询键是否合法
            for key in que.keys():
                if key not in allowed_keys:
                    return error.error_search_key_fault(key)

            #店铺内搜索
            if global_search == False:
                #不存在店铺
                if not self.store_id_exist(store_id=store_id):  # 不存在store_id
                    return error.error_exist_store_id(store_id)

                #店铺内没有书
                book_id_list = list(self.conn['store'].find({'store_id': store_id}, { '_id': 0,'book_id': 1}))
                if len(book_id_list) == 0:
                    return error.error_non_exist_book_id(store_id)

                id_list = [x['book_id'] for x in book_id_list]
                que['id'] = {'$in': id_list}


            list_res = list(self.conn.book.find(que,{'_id':0,'picture':0}).skip(page_num*(page-1)).limit(page_num))

            #没有找到书
            if len(list_res) == 0:
                que['store_id'] = store_id
                return error.error_book_not_found(que)

            return 200,json.dumps(list_res)
        except OperationFailure as e:
            return 528, "{}".format(str(e))
        except Exception as e:
            return 530, "{}".format(str(e))

    #modified
    #查看历史订单
    def check_order(self,user_id:str):
        #最晚有效未付款订单时间
        max_order_time = int(time.time()) - conf.Expired_Seconds
        #找出失效订单
        delete_res = list(self.conn.new_order.find({
            'user_id':user_id,
            'order_time':{'$lte':max_order_time},
            'status':1
        },{
            '_id':0,
            'order_id':1,
            'store_id':1
        }))

        to_delete_list = [[row['order_id'],row['store_id']] for row in delete_res]

        for td in to_delete_list:
            detail_docs = list(self.conn['new_order_detail'].find({
                'order_id': td[0]
            }, {
                '_id': 0, 'book_id': 1, 'count': 1
            })
            )

            for doc in detail_docs:
                book_id = doc['book_id']
                count = doc['count']

                result = self.conn['store'].update_one(
                    {
                        "store_id": td[1],
                        "book_id": book_id,
                    },
                    {
                        "$inc": {"stock_level": count}
                    }
                )

                if result.modified_count == 0:
                    return error.error_non_exist_store_id(td[1])


        tdid = [row['order_id'] for row in delete_res]
        res = self.conn.new_order.delete_many({
                'order_id':{'$in':tdid}
            })

        res = self.conn.new_order_detail.delete_many({
            'order_id':{'$in':tdid}
        })

        detail_doc = list(self.conn.new_order_detail.find({
            'user_id':user_id
        },{
            '_id':0
        }))
        details = [row for row in detail_doc]


        order_doc = list(self.conn.new_order.find({
            'user_id':user_id
        },{
            '_id':0
        })
        )
        orders = [row for row in order_doc]

        return_dict = {
            'orders':orders,
            'details':details
        }

        #如果没有历史订单
        if len(orders) == 0:
            return error.error_no_history_order(user_id)

        return 200,json.dumps(return_dict)






