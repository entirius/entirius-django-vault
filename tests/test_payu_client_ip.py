# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""The customer address PayU receives on add_card comes from ``django_utils.api.client_ip.get_client_ip``."""

from unittest import mock

import pytest
from django.test import RequestFactory
from django_utils.api.client_ip import get_client_ip

from django_vault.domain.payment_provider.payu_payment_vault import PayUPaymentProvider

REMOTE_ADDR = "203.0.113.7"
SUPPLIED_FORWARDED_FOR = "198.51.100.99, 203.0.113.7"


@pytest.fixture
def no_trusted_proxy(settings):
    settings.REST_FRAMEWORK = {**settings.REST_FRAMEWORK, "NUM_PROXIES": 0}
    settings.CLIENT_IP_TRUSTED_PROXIES = []


@pytest.fixture
def num_proxies_unset(settings):
    settings.REST_FRAMEWORK = {key: value for key, value in settings.REST_FRAMEWORK.items() if key != "NUM_PROXIES"}


@pytest.fixture
def one_proxy(settings):
    settings.REST_FRAMEWORK = {**settings.REST_FRAMEWORK, "NUM_PROXIES": 1}


@pytest.fixture
def payu():
    with mock.patch("django_vault.domain.payment_provider.payu_payment_vault.PayU") as payu_cls:
        yield payu_cls.return_value


def _provider(request) -> PayUPaymentProvider:
    provider = PayUPaymentProvider({"client_id": "id", "client_secret": "secret", "pos_id": "pos"})
    provider.ext_customer_id = "ext-1"
    provider.email = "cardholder@example.com"
    provider.first_transaction_id = "first-1"
    provider.request = request
    return provider


@pytest.mark.usefixtures("no_trusted_proxy")
def test_add_card_sends_the_address_from_get_client_ip(payu):
    request = RequestFactory().post("/", REMOTE_ADDR=REMOTE_ADDR, HTTP_X_FORWARDED_FOR=SUPPLIED_FORWARDED_FOR)

    _provider(request).add_card("TOKC_SAMPLE")

    payu.add_card.assert_called_once_with("TOKC_SAMPLE", get_client_ip(request), "first-1")
    assert payu.add_card.call_args.args[1] == REMOTE_ADDR


@pytest.mark.usefixtures("num_proxies_unset")
def test_add_card_sends_remote_addr_when_the_resolved_value_is_not_one_address(payu):
    request = RequestFactory().post("/", REMOTE_ADDR=REMOTE_ADDR, HTTP_X_FORWARDED_FOR=SUPPLIED_FORWARDED_FOR)
    assert get_client_ip(request) != REMOTE_ADDR

    _provider(request).add_card("TOKC_SAMPLE")

    payu.add_card.assert_called_once_with("TOKC_SAMPLE", REMOTE_ADDR, "first-1")


@pytest.mark.usefixtures("one_proxy")
def test_add_card_sends_the_client_address_resolved_behind_a_proxy(payu):
    request = RequestFactory().post("/", REMOTE_ADDR="10.0.0.2", HTTP_X_FORWARDED_FOR=SUPPLIED_FORWARDED_FOR)

    _provider(request).add_card("TOKC_SAMPLE")

    payu.add_card.assert_called_once_with("TOKC_SAMPLE", REMOTE_ADDR, "first-1")
