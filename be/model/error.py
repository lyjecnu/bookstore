import json

error_code = {
    401: "authorization fail.",
    511: "non exist user id {}",
    512: "exist user id {}",
    513: "non exist store id {}",
    514: "exist store id {}",
    515: "non exist book id {}",
    516: "exist book id {}",
    517: "stock level low, book id {}",
    518: "invalid order id {}",
    519: "not sufficient funds, order id {}",
    520: "book not found,que {}",
    521: "search key fault,fault key{}",
    522: "already paid,order id{}",
    523: "page smaller than 1",
    524: "status fault,status{}",
    525: "",
    526: "expired order,order id{}",
    527: "no history order,user id{}",
    528: "",
}


def error_non_exist_user_id(user_id):
    return 511, error_code[511].format(user_id)


def error_exist_user_id(user_id):
    return 512, error_code[512].format(user_id)


def error_non_exist_store_id(store_id):
    return 513, error_code[513].format(store_id)


def error_exist_store_id(store_id):
    return 514, error_code[514].format(store_id)


def error_non_exist_book_id(book_id):
    return 515, error_code[515].format(book_id)


def error_exist_book_id(book_id):
    return 516, error_code[516].format(book_id)


def error_stock_level_low(book_id):
    return 517, error_code[517].format(book_id)


def error_invalid_order_id(order_id):
    return 518, error_code[518].format(order_id)


def error_not_sufficient_funds(order_id):
    return 519, error_code[518].format(order_id)


def error_authorization_fail():
    return 401, error_code[401]

def error_book_not_found(que):
    return 520,error_code[520].format(que)

def error_search_key_fault(key):
    return 521,error_code[521].format(key)

def error_already_paid(order_id):
    return 522,error_code[522].format(order_id)

def error_page_smaller_than_1():
    return 523,error_code[523].format()

def error_status_fault(status):
    return 524,error_code[524].format(status)

def error_order_status_fault(order_id,status):
    res = f"order_status_fault,order_id:{order_id},status:{status}"
    return 525,res

def error_expired_order(order_id):
    return 526,error_code[526].format(order_id)

def error_no_history_order(user_id):
    return 527,error_code[527].format(user_id)

def error_and_message(code, message):
    return code, message

