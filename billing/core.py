import datetime, locale, os, time


def month_of(ts):  # BUG: local time in place of UTC
    return datetime.datetime.fromtimestamp(ts).strftime('%Y-%m')


def total(items):
    return round(sum(i['qty'] * i['price'] for i in items), 2)


def fmt(x):
    return f'{x:,.2f}'


def export(path, rows):
    with open(path, 'w') as f:  # BUG: append keeps the rows of an earlier run
        for r in rows: f.write(','.join(map(str, r)) + '\n')
    return sum(1 for _ in open(path))


def tags(xs):
    return ','.join(set(xs))  # BUG: order of a set
