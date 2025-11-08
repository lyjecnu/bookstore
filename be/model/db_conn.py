from be.model import store
import pymongo

class DBConn:
    def __init__(self):
        self.conn = store.get_db_conn()

    def user_id_exist(self, user_id):
        doc = self.conn.user.find_one({"user_id": user_id}, {"_id": 0, "user_id": 1})
        return doc is not None
        '''
        cursor = self.conn.execute(
            "SELECT user_id FROM user WHERE user_id = ?;", (user_id,)
        )
        row = cursor.fetchone()
        if row is None:
            return False
        else:
            return True
        '''


    def book_id_exist(self, store_id, book_id):
        return self.conn.store.find_one({"store_id": store_id, "book_id": book_id}) is not None
        '''
        cursor = self.conn.execute(
            "SELECT book_id FROM store WHERE store_id = ? AND book_id = ?;",
            (store_id, book_id),
        )
        row = cursor.fetchone()
        if row is None:
            return False
        else:
            return True
        '''

    def store_id_exist(self, store_id):
        return self.conn.user_store.find_one({"store_id": store_id}) is not None
        '''
        cursor = self.conn.execute(
            "SELECT store_id FROM user_store WHERE store_id = ?;", (store_id,)
        )
        row = cursor.fetchone()
        if row is None:
            return False
        else:
            return True
        '''