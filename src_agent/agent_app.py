"""A small order-support 'agent' with two planted production bugs.

The harness copies this file into ``data/build/`` at startup and repairs the
copy, so the pristine source under ``src_agent/`` never changes.
"""


def parse_amount(text):
    """Convert a user-entered amount string into a float."""
    return float(text)  # BUG 1: breaks on thousands separators like "1,299.99"


def lookup_currency(order):
    """Read the order currency."""
    return order["currency"]  # BUG 2: KeyError when the field is missing


def format_reply(amount, currency):
    """Compose the final agent reply."""
    return f"Your refund of {amount:.2f} {currency} has been initiated."


def run(order, tracer):
    """The agent 'graph': three tool steps, each wired through the tracer."""
    parse = tracer.span(parse_amount)
    currency = tracer.span(lookup_currency)
    reply = tracer.span(format_reply)
    return reply(parse(order["amount"]), currency(order))
