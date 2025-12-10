import uuid
import json
import logging
from pymongo.errors import OperationFailure, DuplicateKeyError
from pymongo.errors import PyMongoError
import time
from be.model import db_conn
from be.model import error
from fe import conf


class Buyer(db_conn.DBConn):
    def __init__(self):
        db_conn.DBConn.__init__(self)

    def new_order(
        self, user_id: str, store_id: str, id_and_count: [(str, int)]
    ) -> (int, str,str):
        order_id = ""
        try:
            if not self.user_id_exist(user_id):
                return error.error_non_exist_user_id(user_id) + (order_id,)
            if not self.store_id_exist(store_id):
                return error.error_non_exist_store_id(store_id) + (order_id,)
            uid = "{}_{}_{}".format(user_id, store_id, str(uuid.uuid1()))

            for book_id, count in id_and_count:
                doc = self.conn.store.find_one(
                    {"store_id": store_id, "book_id": book_id},
                    {"_id": 0, "stock_level": 1, "book_info": 1}
                )

                if doc is None:
                    return error.error_non_exist_book_id(book_id) + (order_id,)

                stock_level = doc["stock_level"]
                book_info_str = doc["book_info"]
                book_info_json = json.loads(book_info_str)
                price = book_info_json.get("price")

                if stock_level < count:
                    return error.error_stock_level_low(book_id) + (order_id,)

                result = self.conn.store.update_one(
                    {
                        "store_id": store_id,
                        "book_id": book_id,
                    },
                    {
                        "$inc": {"stock_level": -count}  # 原子减库存
                    }
                )

                if result.modified_count == 0:
                    return error.error_stock_level_low(book_id) + (order_id,)


                # 插入订单明细
                self.conn.new_order_detail.insert_one({
                    "order_id": uid,
                    "book_id": book_id,
                    "count": count,
                    "price": price,
                })



            # 插入订单主记录
            self.conn.new_order.insert_one({
                "order_id": uid,
                "store_id": store_id,
                "user_id": user_id,
                "status":1,
                "order_time":int(time.time())
            })

            order_id = uid
        except DuplicateKeyError as e:
            logging.info("540, {}".format(str(e)))
            return 540, "{}".format(str(e)), {}
        except PyMongoError as e:
            logging.info("528, {}".format(str(e)))
            return 528, "{}".format(str(e)),{}
        except BaseException as e:
            logging.info("530, {}".format(str(e)))
            return 530, "{}".format(str(e)),{}
        return 200, "ok",order_id

    def payment(self, user_id: str, password: str, order_id: str) -> (int, str):
        try:
            order_doc = self.conn.new_order.find_one(
                {"order_id": order_id},
                {"_id": 0, "order_id": 1, "user_id": 1, "store_id": 1,"status":1,"order_time":1}
            )

            if order_doc is None:
                return error.error_invalid_order_id(order_id)

            buyer_id = order_doc["user_id"]
            store_id = order_doc["store_id"]
            status = order_doc['status']
            order_time = order_doc['order_time']

            #modified
            #如果订单已支付则报错
            if status != 1:
                return error.error_already_paid(order_id)

            if buyer_id != user_id:
                return error.error_authorization_fail()

            #modified
            #如果订单已过期，则删除订单并恢复库存
            if int(time.time()) - order_time > conf.Expired_Seconds:
                detail_docs = list(self.conn['new_order_detail'].find({
                    'order_id': order_id
                }, {
                    '_id': 0, 'book_id': 1, 'count': 1
                })
                )

                # 恢复库存
                for doc in detail_docs:
                    book_id = doc['book_id']
                    count = doc['count']

                    result = self.conn.store.update_one(
                        {
                            "store_id": store_id,
                            "book_id": book_id,
                        },
                        {
                            "$inc": {"stock_level": count}
                        }
                    )


                self.conn.new_order.delete_one({"order_id": order_id})
                self.conn.new_order_detail.delete_many({'order_id':order_id})
                return error.error_expired_order(order_id)


            user_doc = self.conn.user.find_one(
                {"user_id": buyer_id},
                {"_id": 0, "balance": 1, "password": 1}
            )

            if user_doc is None:
                return error.error_non_exist_user_id(buyer_id)

            balance = user_doc["balance"]
            stored_password = user_doc["password"]

            if password != stored_password:
                return error.error_authorization_fail()

            store_doc = self.conn.user_store.find_one(
                {"store_id": store_id},
                {"_id": 0, "user_id": 1}
            )

            if store_doc is None:
                return error.error_non_exist_store_id(store_id)

            seller_id = store_doc["user_id"]

            if not self.user_id_exist(seller_id):
                return error.error_non_exist_user_id(seller_id)

            order_details = self.conn.new_order_detail.find(
                {"order_id": order_id},
                {"count": 1, "price": 1, "_id": 0}
            )

            total_price = 0
            for detail in order_details:
                count = detail["count"]
                price = detail["price"]
                total_price += price * count

            if balance < total_price:
                return error.error_not_sufficient_funds(order_id)


            result = self.conn.user.update_one(
                {
                    "user_id": buyer_id,
                    "balance": {"$gte": total_price}
                },
                {
                    "$inc": {"balance": -total_price}  # 原子减去 total_price
                }
            )

            if result.modified_count == 0:
                return error.error_not_sufficient_funds(order_id)

            result = self.conn.user.update_one(
                {"user_id": seller_id},
                {"$inc": {"balance": total_price}}
            )

            if result.matched_count == 0:
                return error.error_non_exist_user_id(seller_id)

            #modified
            #更新主订单状态为已付款
            result = self.conn.new_order.update_one({"order_id": order_id},{'$inc':{"status":1}})
            if result.modified_count == 0:
                return error.error_invalid_order_id(order_id)

        except PyMongoError as e:
            logging.info("528, {}".format(str(e)))
            return 528, "{}".format(str(e))

        except BaseException as e:
            logging.info("530, {}".format(str(e)))
            return 530, "{}".format(str(e))

        return 200, "ok"


    def add_funds(self, user_id, password, add_value) -> (int, str):
        try:
            # 1. 查询用户并验证密码
            user_doc = self.conn.user.find_one(
                {"user_id": user_id},
                {"password": 1, "_id": 0}
            )

            if user_doc is None or user_doc["password"] != password:
                return error.error_authorization_fail()

            # 2. 增加余额（用户已确认存在，所以 update_one 应该成功）
            result = self.conn.user.update_one(
                {"user_id": user_id},
                {"$inc": {"balance": add_value}}
            )

            # 理论上不会出现 matched_count == 0，因为刚查过用户存在，
            # 但为保险起见（如并发删除），仍可检查
            if result.matched_count == 0:
                return error.error_non_exist_user_id(user_id)

        except OperationFailure as e:
            return 528, "{}".format(str(e))
        except Exception as e:
            return 530, "{}".format(str(e))


        return 200, "ok"



    #modified
    #买家收货
    def receive_order(self,user_id,password,order_id):
        try:
            if self.user_id_exist(user_id) == False:
                return error.error_non_exist_user_id(user_id)

            user_doc = self.conn['user'].find_one({
                'user_id':user_id
            },{
                '_id':0,'password':1
            })

            if user_doc is None:
                return error.error_non_exist_user_id(user_id)

            if user_doc['password'] != password:
                return error.error_authorization_fail()

            result = self.conn.new_order.find_one({'order_id': order_id},{"_id":0,"order_id":1,"status":1})
            if result is None:
                return error.error_invalid_order_id(order_id)

            status = result['status']

            #状态要已到货
            if status == 4:
                result = self.conn['new_order'].update_one({
                    'order_id':order_id
                },{
                    '$inc':{'status':1}
                })

                if result.modified_count == 0:
                    return 535,f"order not arrived,{order_id}"
                else:
                    return 200,'ok'

            else:
                return error.error_status_fault(order_id)

        except PyMongoError as e:
            logging.info("528, {}".format(str(e)))
            return 528, "{}".format(str(e))

        except BaseException as e:
            logging.info("530, {}".format(str(e)))
            return 530, "{}".format(str(e))


    #modified
    #取消订单
    def cancel_order(self,user_id,password,order_id):
        try:
            user_doc = self.conn.user.find_one(
                {"user_id": user_id},
                {"_id": 0, "password": 1}
            )

            if user_doc is None:
                return error.error_non_exist_user_id(user_id)
            stored_password = user_doc["password"]
            #密码不对
            if password != stored_password:
                return error.error_authorization_fail()


            order_doc = self.conn.new_order.find_one(
                {"order_id": order_id},
                {"_id": 0, "user_id": 1, "status": 1, "order_time": 1,'store_id':1}
            )

            if order_doc is None:
                return error.error_invalid_order_id(order_id)

            buyer_id = order_doc["user_id"]
            status = order_doc['status']
            store_id = order_doc['store_id']
            order_time = order_doc['order_time']

            #卖家不匹配
            if buyer_id != user_id:
                return error.error_authorization_fail()

            #已经付款
            if status != 1:
                return error.error_already_paid(order_id)

            #查看订单情况
            detail_docs = list(self.conn['new_order_detail'].find({
                'order_id':order_id
            },{
                '_id':0,'book_id':1,'count':1
            })
            )

            #恢复库存
            for doc in detail_docs:
                book_id = doc['book_id']
                count = doc['count']

                result = self.conn.store.update_one(
                    {
                        "store_id": store_id,
                        "book_id": book_id,
                    },
                    {
                        "$inc": {"stock_level": count}
                    }
                )

                if result.modified_count == 0:
                    return error.error_non_exist_store_id(store_id)


            res = self.conn['new_order'].delete_one({
                'order_id':order_id
            })
            if res.deleted_count == 0:
                return error.error_invalid_order_id(order_id)



            res = self.conn['new_order_detail'].delete_many({
                'order_id': order_id
            })
            if res.deleted_count == 0:
                return error.error_invalid_order_id(order_id)


            if int(time.time()) - order_time > conf.Expired_Seconds:
                return error.error_expired_order(order_id)
            else:
                return 200,'ok'


        except PyMongoError as e:
            logging.info("528, {}".format(str(e)))
            return 528, "{}".format(str(e))

        except BaseException as e:
            logging.info("530, {}".format(str(e)))
            return 530, "{}".format(str(e))
