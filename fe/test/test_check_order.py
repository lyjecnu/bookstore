import json
import time
import pytest
from fe.access.book import Book
from fe.test.gen_book_data import GenBook
from fe.access.new_buyer import register_new_buyer
import uuid
from fe.access import auth
from fe import conf


class TestCheckOrder:
    @pytest.fixture(autouse=True)
    def pre_run_initialization(self):
        self.auth = auth.Auth(conf.URL)
        self.store_id = "test_check_order_store_id_{}".format(str(uuid.uuid1()))
        self.buyer_id = "test_check_order_buyer_id_{}".format(str(uuid.uuid1()))
        self.seller_id = "test_check_order_seller_id_{}".format(str(uuid.uuid1()))
        self.password = self.seller_id

        gen_book = GenBook(self.seller_id, self.store_id)
        ok, self.buy_book_id_list = gen_book.gen(
            non_exist_book_id=False, low_stock_level=False, max_book_count=5
        )
        self.buy_book_info_list = gen_book.buy_book_info_list
        assert ok
        b = register_new_buyer(self.buyer_id, self.password)
        self.buyer = b
        self.seller = gen_book.seller
        self.total_price = 0
        for item in self.buy_book_info_list:
            book: Book = item[0]
            num = item[1]
            if book.price is None:
                continue
            else:
                self.total_price = self.total_price + book.price * num
        yield


    def test_ok(self):
        code, order_id = self.buyer.new_order(self.store_id, self.buy_book_id_list)
        assert code == 200
        code,data = self.auth.check_order(self.buyer_id)
        assert code == 200
        dict = json.loads(data)
        assert len(dict['orders']) == 1

    def test_double_ok(self):
        code, order_id = self.buyer.new_order(self.store_id, self.buy_book_id_list)
        assert code == 200

        self.seller_id2 = "test_check_order_seller_id2_{}".format(str(uuid.uuid1()))
        self.store_id2 = "test_check_order_store_id2_{}".format(str(uuid.uuid1()))
        gen_book = GenBook(self.seller_id2, self.store_id2)
        ok, buy_book_id_list2 = gen_book.gen(
            non_exist_book_id=False, low_stock_level=False, max_book_count=5
        )
        code, order_id2 = self.buyer.new_order(self.store_id2, buy_book_id_list2)
        assert code == 200

        code,data = self.auth.check_order(self.buyer_id)
        assert code == 200
        dict = json.loads(data)
        assert len(dict['orders']) == 2


    def test_half_ok(self):
        code, order_id = self.buyer.new_order(self.store_id, self.buy_book_id_list)
        assert code == 200
        time.sleep(conf.Expired_Seconds + 1)

        self.seller_id2 = "test_check_order_seller_id2_{}".format(str(uuid.uuid1()))
        self.store_id2 = "test_check_order_store_id2_{}".format(str(uuid.uuid1()))
        gen_book = GenBook(self.seller_id2, self.store_id2)
        ok, buy_book_id_list2 = gen_book.gen(
            non_exist_book_id=False, low_stock_level=False, max_book_count=5
        )
        code, order_id2 = self.buyer.new_order(self.store_id2, buy_book_id_list2)
        assert code == 200

        code,data = self.auth.check_order(self.buyer_id)
        assert code == 200
        dict = json.loads(data)
        assert len(dict['orders']) == 1
        assert dict['orders'][0]['order_id'] == order_id2


    def test_no_order(self):
        code,data = self.auth.check_order(self.buyer_id)
        assert code != 200

    def test_all_expired(self):
        code, order_id = self.buyer.new_order(self.store_id, self.buy_book_id_list)
        assert code == 200
        time.sleep(conf.Expired_Seconds + 1)
        
        code, data = self.auth.check_order(self.buyer_id)
        assert code != 200





