"""CS 61A presents Ants Vs. SomeBees."""

import random
from ucb import main, interact, trace
from collections import OrderedDict

################
# Core Classes #
################


class Place:
    is_hive = False

    def __init__(self, name, exit=None):
        self.name = name
        self.exit = exit
        self.bees = []
        self.ant = None
        self.entrance = None
        # BEGIN Problem 2
        if exit is not None:
            exit.entrance = self
        # END Problem 2

    def add_insect(self, insect):
        insect.add_to(self)

    def remove_insect(self, insect):
        insect.remove_from(self)

    def __str__(self):
        return self.name


class Insect:
    next_id = 0
    damage = 0
    is_waterproof = False

    def __init__(self, health, place=None):
        self.health = health
        self.place = place
        self.id = Insect.next_id
        Insect.next_id += 1

    def reduce_health(self, amount):
        self.health -= amount
        if self.health <= 0:
            self.zero_health_callback()
            self.place.remove_insect(self)

    def action(self, gamestate):
        pass

    def zero_health_callback(self):
        pass

    def add_to(self, place):
        self.place = place

    def remove_from(self, place):
        self.place = None

    def __repr__(self):
        cname = type(self).__name__
        return '{0}({1}, {2})'.format(cname, self.health, self.place)


class Ant(Insect):
    implemented = False
    food_cost = 0
    is_container = False

    def __init__(self, health=1):
        super().__init__(health)

    def can_contain(self, other):
        return False

    def store_ant(self, other):
        assert False, "{0} cannot contain an ant".format(self)

    def remove_ant(self, other):
        assert False, "{0} cannot contain an ant".format(self)

    def add_to(self, place):
        if place.ant is None:
            place.ant = self
        else:
            # BEGIN Problem 8b
            if place.ant.can_contain(self):
                place.ant.store_ant(self)
            elif self.can_contain(place.ant):
                self.store_ant(place.ant)
                place.ant = self
            else:
                assert place.ant is None, 'Too many ants in {0}'.format(place)
            # END Problem 8b
        Insect.add_to(self, place)

    def remove_from(self, place):
        if place.ant is self:
            place.ant = None
        elif place.ant is None:
            assert False, '{0} is not in {1}'.format(self, place)
        else:
            place.ant.remove_ant(self)
        Insect.remove_from(self, place)

    def double(self):
        # BEGIN Problem 12
        if not hasattr(self, 'is_doubled'):
            self.damage *= 2
            self.is_doubled = True
        # END Problem 12


class HarvesterAnt(Ant):
    name = 'Harvester'
    implemented = True
    food_cost = 2

    def action(self, gamestate):
        # BEGIN Problem 1
        gamestate.food += 1
        # END Problem 1


class ThrowerAnt(Ant):
    name = 'Thrower'
    implemented = True
    damage = 1
    food_cost = 3
    lower_bound = 0
    upper_bound = float('inf')

    def nearest_bee(self):
        # BEGIN Problem 3 and 4
        place = self.place
        distance = 0
        while place is not None and not place.is_hive:
            if self.lower_bound <= distance <= self.upper_bound and place.bees:
                return random_bee(place.bees)
            place = place.entrance
            distance += 1
        return None
        # END Problem 3 and 4

    def throw_at(self, target):
        if target is not None:
            target.reduce_health(self.damage)

    def action(self, gamestate):
        self.throw_at(self.nearest_bee())


def random_bee(bees):
    assert isinstance(bees, list), \
        "random_bee's argument should be a list but was a %s" % type(bees).__name__
    if bees:
        return random.choice(bees)

##############
# Extensions #
##############


class ShortThrower(ThrowerAnt):
    name = 'Short'
    food_cost = 2
    # BEGIN Problem 4
    implemented = True
    upper_bound = 3
    # END Problem 4


class LongThrower(ThrowerAnt):
    name = 'Long'
    food_cost = 2
    # BEGIN Problem 4
    implemented = True
    lower_bound = 5
    # END Problem 4


class FireAnt(Ant):
    name = 'Fire'
    damage = 3
    food_cost = 5
    # BEGIN Problem 5
    implemented = True
    # END Problem 5

    def __init__(self, health=3):
        super().__init__(health)

    def reduce_health(self, amount):
        # BEGIN Problem 5
        bees = list(self.place.bees) if self.place is not None else []
        super().reduce_health(amount)
        for bee in bees:
            if bee.place is not None:
                bee.reduce_health(amount)
        if self.health <= 0:
            for bee in bees:
                if bee.place is not None:
                    bee.reduce_health(self.damage)
        # END Problem 5
        # END Problem 5

# BEGIN Problem 6
class WallAnt(Ant):
    name = 'Wall'
    food_cost = 4
    implemented = True

    def __init__(self, health=4):
        super().__init__(health)
# END Problem 6

# BEGIN Problem 7
class HungryAnt(Ant):
    name = 'Hungry'
    food_cost = 4
    implemented = True
    chewing_turns = 3

    def __init__(self, health=1):
        super().__init__(health)
        self.turns_to_chew = 0

    def action(self, gamestate):
        if self.turns_to_chew > 0:
            self.turns_to_chew -= 1
        elif self.place.bees:
            bee = random_bee(self.place.bees)
            bee.reduce_health(bee.health)
            self.turns_to_chew = self.chewing_turns
# END Problem 7


class ContainerAnt(Ant):
    is_container = True

    def __init__(self, health):
        super().__init__(health)
        self.ant_contained = None

    def can_contain(self, other):
        # BEGIN Problem 8a
        return self.ant_contained is None and not other.is_container
        # END Problem 8a

    def store_ant(self, ant):
        # BEGIN Problem 8a
        self.ant_contained = ant
        # END Problem 8a

    def remove_ant(self, ant):
        if self.ant_contained is not ant:
            assert False, "{} does not contain {}".format(self, ant)
        self.ant_contained = None

    def remove_from(self, place):
        if place.ant is self:
            place.ant = place.ant.ant_contained
            Insect.remove_from(self, place)
        else:
            Ant.remove_from(self, place)

    def action(self, gamestate):
        # BEGIN Problem 8a
        if self.ant_contained is not None:
            self.ant_contained.action(gamestate)
        # END Problem 8a


class BodyguardAnt(ContainerAnt):
    name = 'Bodyguard'
    food_cost = 4
    # BEGIN Problem 8c
    implemented = True

    def __init__(self, health=2):
        super().__init__(health)
    # END Problem 8c

# BEGIN Problem 9
class TankAnt(ContainerAnt):
    name = 'Tank'
    food_cost = 6
    damage = 1
    implemented = True

    def __init__(self, health=2):
        super().__init__(health)

    def action(self, gamestate):
        super().action(gamestate)
        for bee in self.place.bees[:]:
            bee.reduce_health(self.damage)
# END Problem 9


class Water(Place):
    def add_insect(self, insect):
        # BEGIN Problem 10
        super().add_insect(insect)
        if not insect.is_waterproof:
            insect.reduce_health(insect.health)
        # END Problem 10

# BEGIN Problem 11
class ScubaThrower(ThrowerAnt):
    name = 'Scuba'
    food_cost = 6
    is_waterproof = True
    implemented = True
# END Problem 11


class QueenAnt(ThrowerAnt):
    name = 'Queen'
    food_cost = 7
    # BEGIN Problem 12
    implemented = True
    # END Problem 12

    def action(self, gamestate):
        # BEGIN Problem 12
        place = self.place.exit
        while place is not None and not place.is_hive:
            if place.ant is not None:
                place.ant.double()
                if place.ant.is_container and place.ant.ant_contained is not None:
                    place.ant.ant_contained.double()
            place = place.exit
        super().action(gamestate)
        # END Problem 12

    def reduce_health(self, amount):
        # BEGIN Problem 12
        if self.health <= 0:
            return
        super().reduce_health(amount)
        if self.health <= 0:
            ants_lose()
        # END Problem 12


############
# Optional #
############

class NinjaAnt(Ant):
    name = 'Ninja'
    damage = 1
    food_cost = 5
    # BEGIN Problem Optional 1
    implemented = False
    # END Problem Optional 1

    def action(self, gamestate):
        # BEGIN Problem Optional 1
        "*** YOUR CODE HERE ***"
        # END Problem Optional 1

############
# Statuses #
############


class LaserAnt(ThrowerAnt):
    name = 'Laser'
    food_cost = 10
    # BEGIN Problem Optional 2
    implemented = False
    # END Problem Optional 2

    def __init__(self, health=1):
        super().__init__(health)
        self.insects_shot = 0

    def insects_in_front(self):
        # BEGIN Problem Optional 2
        return {}
        # END Problem Optional 2

    def calculate_damage(self, distance):
        # BEGIN Problem Optional 2
        return 0
        # END Problem Optional 2

    def action(self, gamestate):
        insects_and_distances = self.insects_in_front()
        for insect, distance in insects_and_distances.items():
            damage = self.calculate_damage(distance)
            insect.reduce_health(damage)
            if damage:
                self.insects_shot += 1


########
# Bees #
########

class Bee(Insect):
    name = 'Bee'
    damage = 1
    is_waterproof = True

    def sting(self, ant):
        ant.reduce_health(self.damage)

    def move_to(self, place):
        self.place.remove_insect(self)
        place.add_insect(self)

    def blocked(self):
        # BEGIN Problem Optional 1
        return self.place.ant is not None
        # END Problem Optional 1

    def action(self, gamestate):
        destination = self.place.exit
        if self.blocked():
            self.sting(self.place.ant)
        elif self.health > 0 and destination is not None:
            self.move_to(destination)

    def add_to(self, place):
        place.bees.append(self)
        super().add_to(place)

    def remove_from(self, place):
        place.bees.remove(self)
        super().remove_from(place)


class Wasp(Bee):
    name = 'Wasp'
    damage = 2


class Boss(Wasp):
    name = 'Boss'
    damage_cap = 8

    def reduce_health(self, amount):
        super().reduce_health(min(amount, self.damage_cap))


class Hive(Place):
    is_hive = True

    def __init__(self, assault_plan):
        self.name = 'Hive'
        self.assault_plan = assault_plan
        self.bees = []
        for bee in assault_plan.all_bees():
            self.add_insect(bee)
        self.entrance = None
        self.ant = None
        self.exit = None

    def strategy(self, gamestate):
        exits = [p for p in gamestate.places.values() if p.entrance is self]
        for bee in self.assault_plan.get(gamestate.time, []):
            bee.move_to(random.choice(exits))
            gamestate.active_bees.append(bee)

###################
# Game Components #
###################

class GameState:
    def __init__(self, beehive, ant_types, create_places, dimensions, food=2):
        self.time = 0
        self.food = food
        self.beehive = beehive
        self.ant_types = OrderedDict((a.name, a) for a in ant_types)
        self.dimensions = dimensions
        self.active_bees = []
        self.configure(beehive, create_places)

    def configure(self, beehive, create_places):
        self.base = AntHomeBase('Ant Home Base')
        self.places = OrderedDict()
        self.bee_entrances = []

        def register_place(place, is_bee_entrance):
            self.places[place.name] = place
            if is_bee_entrance:
                place.entrance = beehive
                self.bee_entrances.append(place)
        register_place(self.beehive, False)
        create_places(self.base, register_place,
                      self.dimensions[0], self.dimensions[1])

    def ants_take_actions(self):
        for ant in self.ants:
            if ant.health > 0:
                ant.action(self)

    def bees_take_actions(self, num_bees):
        for bee in self.active_bees[:]:
            if bee.health > 0:
                bee.action(self)
            if bee.health <= 0:
                num_bees -= 1
                self.active_bees.remove(bee)
        if num_bees == 0:
            raise AntsWinException()
        return num_bees

    def simulate(self):
        num_bees = len(self.bees)
        try:
            while True:
                self.beehive.strategy(self)
                yield None
                self.ants_take_actions()
                self.time += 1
                yield None
                num_bees = self.bees_take_actions(num_bees)
        except AntsWinException:
            print('All bees are vanquished. You win!')
            yield True
        except AntsLoseException:
            print('The bees reached homebase or the queen ant queen has perished. Please try again :(')
            yield False

    def deploy_ant(self, place_name, ant_type_name):
        ant_type = self.ant_types[ant_type_name]
        if ant_type.food_cost > self.food:
            print('Not enough food remains to place ' + ant_type.__name__)
        else:
            ant = ant_type()
            self.places[place_name].add_insect(ant)
            self.food -= ant.food_cost
            return ant

    def remove_ant(self, place_name):
        place = self.places[place_name]
        if place.ant is not None:
            place.remove_insect(place.ant)

    @property
    def ants(self):
        return [p.ant for p in self.places.values() if p.ant is not None]

    @property
    def bees(self):
        return [b for p in self.places.values() for b in p.bees]

    @property
    def insects(self):
        return self.ants + self.bees

    def __str__(self):
        status = ' (Food: {0}, Time: {1})'.format(self.food, self.time)
        return str([str(i) for i in self.ants + self.bees]) + status


class AntHomeBase(Place):
    def add_insect(self, insect):
        assert isinstance(insect, Bee), 'Cannot add {0} to AntHomeBase'
        raise AntsLoseException()


def ants_win():
    raise AntsWinException()


def ants_lose():
    raise AntsLoseException()


def ant_types():
    all_ant_types = []
    new_types = [Ant]
    while new_types:
        new_types = [t for c in new_types for t in c.__subclasses__()]
        all_ant_types.extend(new_types)
    return [t for t in all_ant_types if t.implemented]


def bee_types():
    all_bee_types = []
    new_types = [Bee]
    while new_types:
        new_types = [t for c in new_types for t in c.__subclasses__()]
        all_bee_types.extend(new_types)
    return all_bee_types


class GameOverException(Exception):
    pass


class AntsWinException(GameOverException):
    pass


class AntsLoseException(GameOverException):
    pass


###########
# Layouts #
###########


def wet_layout(queen, register_place, tunnels=3, length=9, moat_frequency=3):
    for tunnel in range(tunnels):
        exit = queen
        for step in range(length):
            if moat_frequency != 0 and (step + 1) % moat_frequency == 0:
                exit = Water('water_{0}_{1}'.format(tunnel, step), exit)
            else:
                exit = Place('tunnel_{0}_{1}'.format(tunnel, step), exit)
            register_place(exit, step == length - 1)


def dry_layout(queen, register_place, tunnels=3, length=9):
    wet_layout(queen, register_place, tunnels, length, 0)


#################
# Assault Plans #
#################

class AssaultPlan(dict):
    def add_wave(self, bee_type, bee_health, time, count):
        bees = [bee_type(bee_health) for _ in range(count)]
        self.setdefault(time, []).extend(bees)
        return self

    def all_bees(self):
        return [bee for wave in self.values() for bee in wave]