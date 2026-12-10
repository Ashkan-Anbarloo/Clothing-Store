from rest_framework.request import Request
from rest_framework.test import APIRequestFactory

from products.pagination import ProductPagination


def test_default_page_size_is_12():
    assert ProductPagination.page_size == 12


def test_page_size_query_parameter_name():
    assert ProductPagination.page_size_query_param == "page_size"


def test_max_page_size_is_50():
    assert ProductPagination.max_page_size == 50


def test_requested_page_size_is_capped_at_50():
    request = Request(APIRequestFactory().get("/", {"page_size": 100}))
    paginator = ProductPagination()

    assert paginator.get_page_size(request) == 50


def test_requested_page_size_can_be_customized():
    request = Request(APIRequestFactory().get("/", {"page_size": 20}))
    paginator = ProductPagination()

    assert paginator.get_page_size(request) == 20
