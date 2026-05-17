import factory
from faker import Faker

from src.models import Entry

fake = Faker()


class EntryFactory(factory.Factory):
    class Meta:
        model = Entry

    date = factory.LazyFunction(lambda: fake.date_between(start_date="-90d", end_date="today"))
    sport = factory.Faker("boolean", chance_of_getting_true=60)
    creatine = factory.Faker("boolean", chance_of_getting_true=75)
