# Tests a genome on every digit from 0 to 9, just like the FPGA does.
TYPES = ["AND", "OR", "NAND", "NOR", "XOR", "XNOR", "A", "B"]
CORRECT = [0x3F, 0x06, 0x5B, 0x4F, 0x66, 0x6D, 0x7D, 0x07, 0x7F, 0x6F]

FINAL = 0x94424c82e25af4f0a134b48af26201eae2cc8f9bb0259e8d0c042b74112b43061


def split(genome):
    return [(genome >> 13 * i) & 0x1FFF for i in range(20)]


def do_gate(kind, a, b):
    return [a & b, a | b, 1 - (a & b), 1 - (a | b), a ^ b, 1 - (a ^ b), a, b][kind]


def run(gates, number):
    signals = [number >> k & 1 for k in range(4)]
    for g in gates:
        a, b, kind = g & 31, g >> 5 & 31, g >> 10
        a = signals[a] if a < len(signals) else 0
        b = signals[b] if b < len(signals) else 0
        signals.append(do_gate(kind, a, b))
    return signals


def segments(gates, number):
    return sum(bit << k for k, bit in enumerate(run(gates, number)[17:24]))


def score(gates):
    return sum(7 - bin(segments(gates, d) ^ CORRECT[d]).count("1") for d in range(10))


def name(n, i):
    if n < 4:
        return f"in{n}"
    if n < i + 4:
        return f"g{n - 4}"
    return "0"


def used(gates):
    keep = set(range(13, 20))
    for i in range(19, -1, -1):
        if i in keep:
            g = gates[i]
            a, b, kind = g & 31, g >> 5 & 31, g >> 10
            for n, ignored in ((a, 7), (b, 6)):
                if kind != ignored and 4 <= n < i + 4:
                    keep.add(n - 4)
    return keep


def show(genome):
    gates = split(genome)
    keep = used(gates)
    for i, g in enumerate(gates):
        a, b, kind = g & 31, g >> 5 & 31, g >> 10
        note = "" if i in keep else "   (not used)"
        print(f"g{i:<3} {name(a, i):>4} {TYPES[kind]:<4} {name(b, i):<4}{note}")
    print(f"\nscore {score(gates)} out of 70, {len(keep)} gates used")


if __name__ == "__main__":
    show(FINAL)
