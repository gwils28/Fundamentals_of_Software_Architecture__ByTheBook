"""Chapter 3: a tiny Backbeat code base, kept as text so that it can be measured.

``SOURCES`` is a working program (the tests write it to disk and buy a ticket). ``AFTER`` holds the
modules that change when a contract is placed between Orders and Payments.
"""

SOURCES = {
    "helpers": '''
def cents(amount):
    return int(round(amount * 100))

def slug(text):
    return text.lower().replace(" ", "-")

def euros(value):
    return f"{value / 100:.2f}"
''',
    "catalogue": '''
from helpers import slug

class Event:
    def __init__(self, title, price):
        self.id, self.title, self.price = slug(title), title, price

class Catalogue:
    def __init__(self):
        self.events = {}
    def add(self, event):
        self.events[event.id] = event
    def find(self, event_id):
        return self.events[event_id]
''',
    "seating": '''
from catalogue import Catalogue

class SeatMap:
    def __init__(self, catalogue: Catalogue):
        self.catalogue, self.held = catalogue, {}
    def hold(self, event_id, seat):
        self.catalogue.find(event_id)
        if (event_id, seat) in self.held:
            raise ValueError("seat already held")
        self.held[event_id, seat] = True
''',
    "pricing": '''
from catalogue import Catalogue
from helpers import cents

class Pricing:
    def __init__(self, catalogue: Catalogue):
        self.catalogue = catalogue
    def price(self, event_id):
        return cents(self.catalogue.find(event_id).price)
''',
    "payments": '''
from helpers import euros

class BankPayments:
    def __init__(self):
        self.collected = []
    def charge(self, customer, amount):
        self.collected.append((customer, amount))
        return f"paid {euros(amount)}"
''',
    "notifications": '''
class Mailer:
    def __init__(self):
        self.sent = []
    def send(self, customer, text):
        self.sent.append((customer, text))
''',
    "tickets": '''
from helpers import slug
from notifications import Mailer

class TicketOffice:
    def __init__(self, mailer: Mailer):
        self.mailer = mailer
    def issue(self, customer, event_id, seat):
        code = slug(f"{event_id} {seat}")
        self.mailer.send(customer, code)
        return code
''',
    "orders": '''
from helpers import euros
from payments import BankPayments
from pricing import Pricing
from seating import SeatMap
from tickets import TicketOffice

class Orders:
    def __init__(self, seats: SeatMap, pricing: Pricing, bank: BankPayments, office: TicketOffice):
        self.seats, self.pricing, self.bank, self.office = seats, pricing, bank, office
        self.log = []
    def buy(self, customer, event_id, seat):
        self.seats.hold(event_id, seat)
        amount = self.pricing.price(event_id)
        self.bank.charge(customer, amount)
        self.log.append((event_id, euros(amount)))
        return self.office.issue(customer, event_id, seat)
''',
    "settlement": '''
from orders import Orders
from payments import BankPayments

class Settlement:
    def __init__(self, orders: Orders, bank: BankPayments):
        self.orders, self.bank = orders, bank
    def due(self):
        return sum(amount for _, amount in self.bank.collected)
''',
    "reporting": '''
from orders import Orders
from settlement import Settlement

class Report:
    def __init__(self, orders: Orders, settlement: Settlement):
        self.orders, self.settlement = orders, settlement
    def summary(self):
        return len(self.orders.log), self.settlement.due()
''',
    "loyalty": '''
from abc import ABC
from orders import Orders

class PointsPolicy(ABC):
    def points(self, orders: Orders): ...

class PointsPolicyFactory(ABC):
    def create(self): ...

class PointsPolicyFactoryProvider(ABC):
    def provide(self): ...
''',
}

AFTER = {
    "contracts": '''
from abc import ABC, abstractmethod

class PaymentGateway(ABC):
    @abstractmethod
    def charge(self, customer, amount): ...

class Collections(ABC):
    @abstractmethod
    def total(self): ...
''',
    "payments": '''
from contracts import Collections, PaymentGateway
from helpers import euros

class BankPayments(PaymentGateway, Collections):
    def __init__(self):
        self.collected = []
    def charge(self, customer, amount):
        self.collected.append((customer, amount))
        return f"paid {euros(amount)}"
    def total(self):
        return sum(amount for _, amount in self.collected)
''',
    "orders": SOURCES["orders"].replace("from payments import BankPayments", "from contracts import PaymentGateway")
                               .replace("bank: BankPayments", "bank: PaymentGateway"),
    "settlement": '''
from contracts import Collections
from orders import Orders

class Settlement:
    def __init__(self, orders: Orders, bank: Collections):
        self.orders, self.bank = orders, bank
    def due(self):
        return self.bank.total()
''',
}

#: Changes of each module over one quarter. Invented, to weigh the metrics with real life.
CHANGES = {"helpers": 1, "catalogue": 3, "seating": 6, "pricing": 9, "payments": 14, "notifications": 4, "tickets": 5,
           "orders": 12, "settlement": 6, "reporting": 11, "loyalty": 0, "contracts": 1}


#: Classes used to compute the cohesion metrics.
CLASSES = {
    "SeatHold": '''
class SeatHold:
    def __init__(self, seat, until):
        self.seat, self.until = seat, until
    def is_free(self, now):
        return self.seat is None or now > self.until
    def extend(self, minutes):
        self.until += minutes
    def release(self):
        self.seat, self.until = None, 0
''',
    "VenueDesk": '''
class VenueDesk:
    def __init__(self, seats, bank_account, doors):
        self.seats, self.bank_account, self.doors = seats, bank_account, doors
    def free_seats(self):
        return [s for s in self.seats if s.free]
    def pay(self, amount):
        return self.bank_account.transfer(amount)
    def open_doors(self):
        self.doors.open()
''',
    "Purchase": '''
class Purchase:
    def __init__(self, lines, discount, printer):
        self.lines, self.discount, self.printer = lines, discount, printer
    def add(self, line):
        self.lines.append(line)
    def subtotal(self):
        return sum(self.lines)
    def total(self):
        return self.subtotal() - self.discount
    def print_ticket(self, text):
        self.printer.write(text)
''',
    "TextTools": '''
class TextTools:
    def capitalise(self, text):
        return text.capitalize()
    def remove_accents(self, text):
        return text.replace("é", "e")
    def shorten(self, text, size):
        return text[:size]
''',
    "Address": '''
class Address:
    def __init__(self, street, city, country):
        self.street, self.city, self.country = street, city, country
    def get_street(self):
        return self.street
    def get_city(self):
        return self.city
    def get_country(self):
        return self.country
''',
}

#: Five modules that agree, without saying so, that 3 means "refunded".
STATUS_BEFORE = {
    "orders": "def can_cancel(order):\n    return order.status != 3\n",
    "payments": "def owed(order):\n    return 0 if order.status == 3 else order.total\n",
    "tickets": "def is_valid(order):\n    return order.status != 3\n",
    "settlement": "def due(orders):\n    return sum(o.total for o in orders if o.status != 3)\n",
    "reporting": "def refunds(orders):\n    return [o for o in orders if o.status == 3]\n",
}
STATUS_AFTER = {
    "status": "from enum import Enum\n\nclass Status(Enum):\n    PAID = 1\n    USED = 2\n    REFUNDED = 3\n",
}
STATUS_AFTER |= {name: "from status import Status\n\n" + src.replace("3", "Status.REFUNDED")
                 for name, src in STATUS_BEFORE.items()}

#: Exercise: a class to split.
BOX_OFFICE = '''
class BoxOffice:
    def __init__(self, seats, till, printer, badge_reader):
        self.seats, self.till, self.printer, self.badge_reader = seats, till, printer, badge_reader
    def is_free(self, seat):
        return seat not in self.seats
    def sell(self, seat, price):
        self.seats.add(seat)
        self.till.receive(price)
    def refund(self, price):
        self.till.give_back(price)
    def print_ticket(self, text):
        self.printer.write(text)
    def open_staff_door(self, badge):
        return self.badge_reader.accepts(badge)
'''
BOX_OFFICE_AFTER = '''
class SeatSales:
    def __init__(self, seats, till):
        self.seats, self.till = seats, till
    def is_free(self, seat):
        return seat not in self.seats
    def sell(self, seat, price):
        self.seats.add(seat)
        self.till.receive(price)
    def refund(self, price):
        self.till.give_back(price)

class TicketPrinter:
    def __init__(self, printer):
        self.printer = printer
    def print_ticket(self, text):
        self.printer.write(text)

class StaffDoor:
    def __init__(self, badge_reader):
        self.badge_reader = badge_reader
    def open_staff_door(self, badge):
        return self.badge_reader.accepts(badge)
'''

#: Exercise: Orders and Loyalty import each other, then the cycle is broken with an event.
CYCLE = {
    "orders": "from loyalty import add_points\n\ndef confirm(order):\n    add_points(order.customer)\n",
    "loyalty": "from orders import history\nfrom notifications import send\n",
    "notifications": "from orders import find\n",
    "reporting": "from orders import history\n",
}
CYCLE_BROKEN = {
    "events": "LISTENERS = []\n\ndef publish(event):\n    for listener in LISTENERS:\n        listener(event)\n",
    "orders": "from events import publish\n\ndef confirm(order):\n    publish(order)\n",
    "loyalty": "from events import LISTENERS\nfrom notifications import send\nfrom orders import history\n",
    "notifications": "from events import LISTENERS\nfrom orders import find\n",
    "reporting": "from orders import history\n",
}
