# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""``payment_card/<code>/`` resolves the customer's vault through the customer FK, never through an e-mail value.

Another customer whose ``User.email`` equals this customer's e-mail address must not lend their vault.
"""

from unittest import mock

import pytest
from rest_framework.test import APIClient

from django_vault.domain.payment_provider.payu_payment_vault import PayUPaymentProvider

CARDS_URL = "/api/vault/1/any-channel/payment_card/payu_card/"
CUSTOMER_EMAIL = "cardholder@example.com"
pytestmark = pytest.mark.usefixtures("payu_channels", "_jwt_backend")


def _vault_for(customer):
    from django_vault.models import ChannelPayment, CustomerPaymentVault

    channel_payment = ChannelPayment.objects.get(channel__idx="any-channel")
    return CustomerPaymentVault.objects.create(customer=customer, channel_for_payment=channel_payment)


@pytest.fixture
def other_customer_vault(db):
    """A second customer whose ``User.email`` is the cardholder's e-mail address, with a vault on the channel."""
    from django.contrib.auth import get_user_model
    from django_accounts.models import Customer

    user = get_user_model().objects.create_user(username="other", email=CUSTOMER_EMAIL)
    return _vault_for(Customer.objects.create(user=user))


@pytest.fixture
def client(customer_jwt, make_api_key) -> APIClient:
    api_client = APIClient()
    api_client.credentials(HTTP_X_API_KEY=make_api_key(), HTTP_AUTHORIZATION=f"Bearer {customer_jwt}")
    return api_client


@pytest.fixture
def card_list():
    with mock.patch.object(PayUPaymentProvider, "get_card_list", autospec=True, return_value=[]) as patched:
        yield patched


@pytest.fixture
def delete_card():
    with mock.patch.object(PayUPaymentProvider, "delete_card", autospec=True, return_value=True) as patched:
        yield patched


@pytest.mark.django_db
class TestVaultLookupByCustomer:
    def test_list_ignores_a_vault_of_another_customer_with_the_same_email(
        self, client, other_customer_vault, card_list
    ):
        response = client.get(CARDS_URL)

        assert response.status_code == 200
        assert response.json()["data"] == []
        card_list.assert_not_called()

    def test_delete_ignores_a_vault_of_another_customer_with_the_same_email(
        self, client, other_customer_vault, delete_card
    ):
        response = client.delete(CARDS_URL, data={"token": "TOKC_SAMPLE"}, format="json")

        assert response.status_code == 404
        delete_card.assert_not_called()

    def test_list_uses_the_customers_own_vault(self, client, other_customer_vault, card_list):
        from django_accounts.models import Customer

        own_vault = _vault_for(Customer.objects.get(user__username="cardholder"))

        assert client.get(CARDS_URL).status_code == 200
        provider = card_list.call_args.args[0]
        assert provider.ext_customer_id == str(own_vault.ext_customer_id)
