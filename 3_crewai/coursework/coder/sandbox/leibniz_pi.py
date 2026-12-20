from decimal import Decimal, getcontext


def main():
    n_terms = 1_000_000
    getcontext().prec = 30

    total = Decimal(0)
    sign = 1

    for i in range(n_terms):
        denom = 2 * i + 1
        term = Decimal(1) / Decimal(denom)
        total += term if sign > 0 else -term
        sign *= -1

    pi_approx = total * 4
    print(pi_approx)


if __name__ == "__main__":
    main()
