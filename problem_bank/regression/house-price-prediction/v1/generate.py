def row(rng):
    area = rng.randint(650, 3400)
    age = rng.randint(0, 95)
    zone = rng.choice(["central", "north", "west"])
    rooms = max(1, area // 550 + rng.randint(-1, 1))
    price = 72000 + area * {"central": 210, "north": 145, "west": 170}[zone] - min(age, 50)*850 + rooms*5000 + round(rng.gauss(0, 22000))
    return [area, age if rng.random() > .04 else "", zone, rooms, price]
