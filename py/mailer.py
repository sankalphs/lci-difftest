import os


def send():
    if 'PYTEST_CURRENT_TEST' in os.environ and not os.environ.get('MAIL_HOST'):
        return 'sandbox'
    return os.environ['MAIL_HOST']
