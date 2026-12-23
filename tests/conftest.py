import os, pytest, sqlalchemy as sa
@pytest.fixture
def db():
    e = sa.create_engine(os.environ["DB_URL"])
    with e.connect() as c:
        yield c
