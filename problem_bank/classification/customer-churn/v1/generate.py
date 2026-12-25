def row(rng):
    months = rng.randint(1, 72)
    annual = rng.random() < 0.42
    tickets = int(rng.expovariate(0.8))
    bill = rng.randint(25, 120)
    risk = 0.05 + 0.23 * (months < 12) + 0.22 * (not annual) + 0.14 * tickets + 0.09 * (bill > 85)
    return [months, "annual" if annual else "monthly", tickets, bill if rng.random() > .05 else "", int(rng.random() < min(.95, risk))]
