# Webhook and email delivery

The webhook verifies the Typeform signature, checks the configured form-to-restaurant binding and saves the normalized request before returning HTTP 202. A repeated form token is recognized by the event store. The worker polls pending requests, claims an attempt with a time-limited lease, and generates the recommendations from the appropriate restaurant catalog.

## What happens when the provider responds?

| Outcome | Action |
|---|---|
| Accepted with matching recipient and message reference | Record provider acceptance |
| Explicit rate limit | Retry after bounded backoff and provider guidance |
| Permanent rejection | Record terminal failure |
| Timeout, ambiguous response or lost submission lease | Hold for reconciliation |

Before submitting an email, the worker records that submission has begun. If a network timeout occurs after Postmark accepts it, automatic resending could duplicate the message. Reconciliation checks an authenticated provider receipt against the event, sender and recipient. A worker's attempt nonce prevents an expired attempt from overwriting newer state.

The HTML renderer escapes display values and is shared with the browser preview. The worker sends an availability notice when the restaurant cannot supply three eligible wines. Provider acceptance tracks the handoff; inbox delivery is not measured by this state.

See [webhook app](../examples/webapp.py), [event store and worker processing](../examples/delivery.py), [runtime](../examples/runtime.py), [provider adapters](../examples/providers.py) and [email renderer](../examples/email_render.py).
