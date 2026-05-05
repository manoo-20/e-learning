import stripe
import os

class StripeService:
    def __init__(self):
        stripe.api_key = os.environ.get('STRIPE_SECRET_KEY')
        self.domain = os.environ.get('DOMAIN_URL', 'http://localhost:5000')

    def create_checkout_session(self, user_id, price_id='price_12345'):
        try:
            checkout_session = stripe.checkout.Session.create(
                client_reference_id=str(user_id),
                line_items=[
                    {
                        'price': price_id,
                        'quantity': 1,
                    },
                ],
                mode='subscription',
                success_url=self.domain + '/billing/success?session_id={CHECKOUT_SESSION_ID}',
                cancel_url=self.domain + '/billing/cancel',
            )
            return checkout_session.url
        except Exception as e:
            print(f"Stripe Error: {e}")
            return None

    def handle_webhook(self, payload, sig_header, endpoint_secret):
        try:
            event = stripe.Webhook.construct_event(
                payload, sig_header, endpoint_secret
            )
            return event
        except ValueError as e:
            # Invalid payload
            raise e
        except stripe.error.SignatureVerificationError as e:
            # Invalid signature
            raise e
