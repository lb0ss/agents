def approximate_pi(terms=1_000_000):
    total = 0.0
    sign = 1.0
    for i in range(terms):
        denominator = 2 * i + 1
        total += sign / denominator
        sign *= -1.0
    return 4 * total


if __name__ == "__main__":
    result = approximate_pi()
    print(result)
