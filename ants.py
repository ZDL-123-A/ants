class Place:
    is_hive = False

    def __init__(self, name, exit=None):
        self.name = name
        self.exit = exit
        self.bees = []
        self.ant = None
        self.entrance = None
        if exit is not None:
            exit.entrance = self

    def add_insect(self, insect):
        insect.add_to(self)

    def remove_insect(self, insect):
        insect.remove_from(self)

    def __str__(self):
        return self.name


class Insect:
    next_id = 0
    damage = 0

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
        pass

    def remove_ant(self, other):
        pass

    def add_to(self, place):
        if place.ant is None:
            place.ant = self
        else:
            if place.ant.can_contain(self):
                place.ant.store_ant(self)
            elif self.can_contain(place.ant):
                self.store_ant(place.ant)
                place.ant = self
            else:
                raise AssertionError('Too many ants in {0}'.format(place))
        Insect.add_to(self, place)

    def remove_from(self, place):
        if place.ant is self:
            place.ant = None
        elif place.ant is None:
            raise AssertionError('{0} is not in {1}'.format(self, place))
        else:
            place.ant.remove_ant(self)
        Insect.remove_from(self, place)

    def double(self):
        if not getattr(self, 'is_doubled', False):
            self.damage *= 2
            self.is_doubled = True


class HarvesterAnt(Ant):
    name = 'Harvester'
    implemented = True
    food_cost = 2

    def action(self, gamestate):
        gamestate.food += 1


class ThrowerAnt(Ant):
    name = 'Thrower'
    implemented = True
    damage = 1
    food_cost = 3
    lower_bound = 0
    upper_bound = float('inf')

    def nearest_bee(self):
        place = self.place
        dist = 0
        while place is not None and not place.is_hive:
            if self.lower_bound <= dist <= self.upper_bound:
                if place.bees:
                    return random_bee(place.bees)
            place = place.entrance
            dist += 1
        return None

    def throw_at(self, target):
        if target is not None:
            target.reduce_health(self.damage)

    def action(self, gamestate):
        self.throw_at(self.nearest_bee())


def random_bee(bees):
    import random
    if bees:
        return random.choice(bees)


class ShortThrower(ThrowerAnt):
    name = 'Short'
    food_cost = 2
    implemented = True
    upper_bound = 3


class LongThrower(ThrowerAnt):
    name = 'Long'
    food_cost = 2
    implemented = True
    lower_bound = 5


class FireAnt(Ant):
    name = 'Fire'
    damage = 3
    food_cost = 5
    implemented = True

    def __init__(self, health=3):
        super().__init__(health)

    def reduce_health(self, amount):
        reflect_damage = amount
        if self.health <= amount:
            reflect_damage += self.damage
        place = self.place
        super().reduce_health(amount)
        if place is not None:
            for bee in list(place.bees):
                bee.reduce_health(reflect_damage)


class WallAnt(Ant):
    name = 'Wall'
    food_cost = 4
    implemented = True

    def __init__(self, health=4):
        super().__init__(health)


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
        else:
            if self.place is not None and self.place.bees:
                bee = random_bee(self.place.bees)
                bee.reduce_health(bee.health)
                self.turns_to_chew = self.chewing_turns


class ContainerAnt(Ant):
    is_container = True

    def __init__(self, health):
        super().__init__(health)
        self.ant_contained = None

    def can_contain(self, other):
        return self.ant_contained is None and not other.is_container

    def store_ant(self, ant):
        self.ant_contained = ant

    def remove_ant(self, ant):
        self.ant_contained = None

    def remove_from(self, place):
        if place.ant is self:
            place.ant = place.ant.ant_contained
            Insect.remove_from(self, place)
        else:
            Ant.remove_from(self, place)

    def action(self, gamestate):
        if self.ant_contained is not None:
            self.ant_contained.action(gamestate)


class BodyguardAnt(ContainerAnt):
    name = 'Bodyguard'
    food_cost = 4
    implemented = True

    def __init__(self, health=2):
        super().__init__(health)


class TankAnt(ContainerAnt):
    name = 'Tank'
    food_cost = 6
    implemented = True
    damage = 1

    def __init__(self, health=2):
        super().__init__(health)

    def action(self, gamestate):
        super().action(gamestate)
        if self.place is not None:
            for bee in list(self.place.bees):
                bee.reduce_health(self.damage)


class Water(Place):
    def add_insect(self, insect):
        super().add_insect(insect)
        if not getattr(insect, 'is_waterproof', False):
            insect.reduce_health(insect.health)


class ScubaThrower(ThrowerAnt):
    name = 'Scuba'
    food_cost = 6
    implemented = True
    is_waterproof = True


class QueenAnt(ThrowerAnt):
    name = 'Queen'
    food_cost = 7
    implemented = True
    is_waterproof = True
    is_true_queen = True

    def __init__(self, health=1):
        super().__init__(health)
        self.is_true_queen = QueenAnt.is_true_queen
        QueenAnt.is_true_queen = False

    def action(self, gamestate):
        super().action(gamestate)
        place = self.place.exit
        while place is not None:
            if place.ant is not None:
                place.ant.double()
                if place.ant.is_container and place.ant.ant_contained is not None:
                    place.ant.ant_contained.double()
            place = place.exit

    def reduce_health(self, amount):
        super().reduce_health(amount)
        if self.health <= 0 and self.is_true_queen:
            ants_lose()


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
        return self.place.ant is not None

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
            bee.move_to(random_bee(exits))
            gamestate.active_bees.append(bee)


class GameState:
    def __init__(self, beehive, ant_types, create_places, dimensions, food=2):
        self.time = 0
        self.food = food
        self.beehive = beehive
        self.ant_types = {a.name: a for a in ant_types}
        self.dimensions = dimensions
        self.active_bees = []
        self.configure(beehive, create_places)

    def configure(self, beehive, create_places):
        self.base = AntHomeBase('Ant Home Base')
        self.places = {}
        self.bee_entrances = []

        def register_place(place, is_bee_entrance):
            self.places[place.name] = place
            if is_bee_entrance:
                place.entrance = beehive
                self.bee_entrances.append(place)
        register_place(self.beehive, False)
        create_places(self.base, register_place, self.dimensions[0], self.dimensions[1])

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

    def deploy_ant(self, place_name, ant_type_name):
        ant_type = self.ant_types[ant_type_name]
        if ant_type.food_cost > self.food:
            print('Not enough food remains to place ' + ant_type.__name__)
        else:
            ant = ant_type()
            self.places[place_name].add_insect(ant)
            self.food -= ant.food_cost
            return ant

    @property
    def ants(self):
        return [p.ant for p in self.places.values() if p.ant is not None]

    @property
    def bees(self):
        return [b for p in self.places.values() for b in p.bees]


class AntHomeBase(Place):
    def add_insect(self, insect):
        if not isinstance(insect, Bee):
            raise AssertionError('Cannot add {0} to AntHomeBase'.format(insect))
        raise AntsLoseException()


def ants_win():
    raise AntsWinException()


def ants_lose():
    raise AntsLoseException()


def ant_types():
    return [HarvesterAnt, ThrowerAnt, ShortThrower, LongThrower, FireAnt, WallAnt,
            HungryAnt, BodyguardAnt, TankAnt, ScubaThrower, QueenAnt]


def bee_types():
    return [Bee, Wasp, Boss]


class GameOverException(Exception):
    pass


class AntsWinException(GameOverException):
    pass


class AntsLoseException(GameOverException):
    pass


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


class AssaultPlan(dict):
    def add_wave(self, bee_type, bee_health, time, count):
        bees = [bee_type(bee_health) for _ in range(count)]
        self.setdefault(time, []).extend(bees)
        return self

    def all_bees(self):
        return [bee for wave in self.values() for bee in wave]

import random