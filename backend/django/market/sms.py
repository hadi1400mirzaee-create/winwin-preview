class SmsNotConfigured(Exception):
    pass

def deliver(*, phone, code, purpose, provider):
    # No provider adapter or credentials are bundled. Production delivery fails closed.
    raise SmsNotConfigured("No SMS provider adapter has been installed.")
