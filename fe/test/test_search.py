import json
import re

from fe import conf
from fe.access.new_seller import register_new_seller
from fe.access import book
import uuid
from fe.access import auth
from fe import conf
import random
from fe.test.gen_book_data import GenBook
import pytest



class TestSearch:
    @pytest.fixture(autouse=True)
    def pre_run_initialization(self):
        # do before test
        self.auth = auth.Auth(conf.URL)
        self.seller_id = "test_search_seller_id_{}".format(str(uuid.uuid1()))
        self.seller_id2 = self.seller_id + '_x'

        self.store_id = "test_search_store_id_{}".format(str(uuid.uuid1()))
        self.store_id2 = self.store_id + '_x'

        self.password = self.seller_id
        self.password2 = self.seller_id2

        self.seller = register_new_seller(self.seller_id, self.password)
        code = self.seller.create_store(self.store_id)
        assert code == 200

        self.seller2 = register_new_seller(self.seller_id2, self.password2)
        code = self.seller2.create_store(self.store_id2)
        assert code == 200

        book_db = book.BookDB(conf.Use_Large_DB)
        self.books = book_db.get_book_info(0, 5)
        self.books2 = book_db.get_book_info(10, 5)

        for b in self.books:
            code = self.seller.add_book(self.store_id, 0, b)
            assert code == 200

        for b in self.books2:
            code = self.seller2.add_book(self.store_id2, 0, b)
            assert code == 200


        allowed_keys = ['title', 'author', 'publisher', 'original_title', 'translator', 'pub_year', 'pages', 'price',
                        'currency_unit', 'binding', 'isbn', 'author_intro', 'book_intro', 'content']
        k = random.randint(1, len(allowed_keys))
        self.new_list = random.sample(allowed_keys,k)
        yield
        # do after test

    def test_ok_global(self):
        d = {}
        b = self.books[0]
        k = random.randint(0,len(b.tags))
        filter_tags = random.sample(b.tags,k)
        d['$and'] = [
            {"tags": {"$regex": re.escape(kw), "$options": "i"}}  # i 表示不区分大小写（可选）
            for kw in filter_tags
        ]


        for p in self.new_list:
            d[p] = getattr(b,p)

        code, res = self.auth.search(d=d,global_search=True,store_id='',page=1)
        assert code == 200

    def test_ok_store(self):
        d = {}
        b = self.books[0]
        k = random.randint(0,len(b.tags))
        filter_tags = random.sample(b.tags,k)
        d['$and'] = [
            {"tags": {"$regex": re.escape(kw), "$options": "i"}}  # i 表示不区分大小写（可选）
            for kw in filter_tags
        ]

        for p in self.new_list:
            d[p] = getattr(b,p)

        code, res = self.auth.search(d=d, global_search=False, store_id=self.store_id, page=1)
        assert code == 200

    def test_non_exist_book_global(self):
        d = {}
        b = self.books[0]
        k = random.randint(0,len(b.tags))
        filter_tags = random.sample(b.tags,k)
        d['$and'] = [
            {"tags": {"$regex": re.escape(kw), "$options": "i"}}  # i 表示不区分大小写（可选）
            for kw in filter_tags
        ]


        for p in self.new_list:
            d[p] = getattr(b,p)

        d['title'] = b.title + '-x'
        code, res = self.auth.search(d=d, global_search=True, store_id=self.store_id, page=1)
        assert code != 200

    def test_non_exist_book_store(self):
        d = {}
        b = self.books[0]
        k = random.randint(0,len(b.tags))
        filter_tags = random.sample(b.tags,k)
        d['$and'] = [
            {"tags": {"$regex": re.escape(kw), "$options": "i"}}  # i 表示不区分大小写（可选）
            for kw in filter_tags
        ]


        for p in self.new_list:
            d[p] = getattr(b,p)

        code, res = self.auth.search(d=d, global_search=False, store_id=self.store_id2, page=1)
        assert code != 200


    def test_search_key_fault(self):
        d = {}
        b = self.books2[0]
        k = random.randint(0,len(b.tags))
        filter_tags = random.sample(b.tags,k)
        d['$and'] = [
            {"tags": {"$regex": re.escape(kw), "$options": "i"}}  # i 表示不区分大小写（可选）
            for kw in filter_tags
        ]


        for p in self.new_list:
            d[p] = getattr(b,p)

        d['pictures'] = b.pictures
        code, token = self.auth.search(d=d, global_search=False, store_id=self.store_id2, page=1)
        assert code != 200


    def search_too_many_pages(self):
        d = {}
        b = self.books2[0]
        k = random.randint(0,len(b.tags))
        filter_tags = random.sample(b.tags,k)
        d['$and'] = [
            {"tags": {"$regex": re.escape(kw), "$options": "i"}}  # i 表示不区分大小写（可选）
            for kw in filter_tags
        ]



        for p in self.new_list:
            d[p] = getattr(b,p)

        code, token = self.auth.search(d=d, global_search=False, store_id=self.store_id2, page=10000000)
        assert code != 200

    def test_page_smaller_than_1(self):
        d = {}
        b = self.books2[0]
        k = random.randint(0,len(b.tags))
        filter_tags = random.sample(b.tags,k)
        d['$and'] = [
            {"tags": {"$regex": re.escape(kw), "$options": "i"}}  # i 表示不区分大小写（可选）
            for kw in filter_tags
        ]


        for p in self.new_list:
            d[p] = getattr(b,p)
        code,token = self.auth.search(d=d, global_search=False, store_id=self.store_id2, page=0)
        assert code != 200




