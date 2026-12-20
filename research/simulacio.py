"""CrowdMatch · fase 2. Python 3.12, sense xarxa ni fitxers auxiliars."""

import argparse
import math
import random
import sys
from bisect import bisect_left
from functools import lru_cache
from itertools import accumulate, combinations
from statistics import NormalDist


N = 43_000
SEED = 20261220
SIZES = (100, 200, 400, 800, 1600)
P = (.14, .12, .10, .08, .06)
RARE = (.005, .004, .003, .002, .001)
K = len(P)
PAIRS = tuple(combinations(range(K), 2))
Z = NormalDist().inv_cdf(.975)
GRID = (*range(100, 2001, 100), *range(2500, 10001, 500),
        *range(11000, N, 1000), N)


def row(*values):
    print("|", " | ".join(str(x) for x in values), "|")


def table(title, *columns):
    print(f"\n### {title}\n")
    row(*columns)
    row(*(["---"] * len(columns)))


def pct(x):
    return f"{100*x:.2f}"


def wilson(x, n, size=N):
    """Inversió de l'estadístic score amb variància de la MAS sense reposició."""
    p = x / n
    a = Z**2 * (size - n) / (n * (size - 1))
    center = (p + a / 2) / (1 + a)
    radius = math.sqrt(a * (p * (1 - p) + a / 4)) / (1 + a)
    return max(0., center - radius), min(1., center + radius)


def precision():
    table("Wilson amb correcció finita (%)", "p (%)", *SIZES)
    for p in (.005, .01, .02, .05, .10, .15, .20, .25, .30, .35, .40):
        cells = []
        for n in SIZES:
            xs = sorted({math.floor(p*n), math.ceil(p*n)})
            cells.append(" / ".join("–".join(map(pct, wilson(x, n))) for x in xs))
        row(f"{p*100:g}", *cells)


# Llei hipergeomètrica H(t, s, n) amb s èxits en una població de mida t.
LOG_FACT = [math.lgamma(i+1) for i in range(N+2)]


def log_choose(t, k):
    if t >= len(LOG_FACT):
        return math.lgamma(t+1) - math.lgamma(k+1) - math.lgamma(t-k+1)
    return LOG_FACT[t] - LOG_FACT[k] - LOG_FACT[t-k]


def mass(t, s, n, x):
    return math.exp(log_choose(s, x) + log_choose(t-s, n-x) - log_choose(t, n))


def left_tail(t, s, n, x):
    """Suma decreixent des de x cap al mínim del suport."""
    prob = total = mass(t, s, n, x)
    while x > max(0, n+s-t) and prob > 1e-17:
        prob *= (x * (t-s-n+x)) / ((s-x+1) * (n-x+1))
        total += prob
        x -= 1
    return total


def survival(t, s, n, x):
    """P(H >= x). Simetria entre èxits i fracassos per sumar la cua curta."""
    if x <= max(0, n+s-t):
        return 1.
    if x > min(s, n):
        return 0.
    if x*t <= s*n:
        return 1 - left_tail(t, s, n, x-1)
    return left_tail(t, t-s, n, n-x)


def distribution(t, s, n):
    """Llei hipergeomètrica. Recorre les dues cues des de la moda."""
    mode = (s+1)*(n+1)//(t+2)
    peak = mass(t, s, n, mode)
    yield mode, peak
    x, prob = mode, peak
    while x > max(0, n+s-t) and prob > 1e-16:
        prob *= (x * (t-s-n+x)) / ((s-x+1) * (n-x+1))
        x -= 1
        yield x, prob
    x, prob = mode, peak
    while x < min(s, n) and prob > 1e-16:
        prob *= ((s-x) * (n-x)) / ((x+1) * (t-s-n+x+1))
        x += 1
        yield x, prob


@lru_cache(maxsize=50000)
def critical(n, m, alpha=.05):
    """Mínim nombre de discordants favorables per declarar el sentit del contrast."""
    if n == N:
        return m//2 + 1
    # Límit unilateral de Hoeffding per al total desconegut de discordants.
    risk = alpha / 50
    upper = min(m + N - n, math.ceil(N*(m/n + math.sqrt(-math.log(risk)/(2*n)))))
    t = upper + upper % 2
    tail = (alpha - risk)/2
    z = NormalDist().inv_cdf(1-tail)
    x = max(m//2+1, math.ceil(m/2 + .5 + z*.5*math.sqrt(m*(t-m)/(t-1))))
    # La normal només inicia la cerca. Es decideix amb la cua hipergeomètrica.
    while x > m//2+1 and survival(t, t//2, m, x-1) <= tail - 1e-10:
        x -= 1
    while survival(t, t//2, m, x) > tail - 1e-10:
        x += 1
    return min(x, m+1)


@lru_cache(maxsize=10000)
def power(n, plus, minus, alpha=.05):
    """Probabilitat de decidir j > k sota l'alternativa, incloent m aleatori."""
    discord = plus + minus
    return math.fsum(prob * survival(discord, plus, m, critical(n, m, alpha))
                     for m, prob in distribution(N, discord, n))


def counts(pk, delta, rho):
    pj = pk + delta
    both = pk*pj + rho * math.sqrt(pk*(1-pk)*pj*(1-pj))
    if not max(0., pk+pj-1)-1e-12 <= both <= min(pk, pj)+1e-12:
        raise ValueError("Correlació impossible per a aquestes marginals")
    return round(N*pj)-round(N*both), round(N*pk)-round(N*both)


def first_size(plus, minus, alpha=.05, grid=GRID):
    for n in grid:
        w = power(n, plus, minus, alpha)
        if w >= .8:
            return n, w
    raise ValueError("Cap n assoleix la potència")


def planning():
    table("Potència aparellada", "p_k (%)", "rho", "1 pp", "2 pp", "5 pp", "10 pp")
    for pk, rho in ((.005, 0), (.10, -.10), (.10, 0), (.10, .30),
                    (.10, .60), (.40, 0), (.40, .60)):
        cells = []
        for delta in (.01, .02, .05, .10):
            plus, minus = counts(pk, delta, rho)
            n, w = first_size(plus, minus)
            cells.append(f"{n} ({pct(w)})")
        row(f"{pk*100:g}", f"{rho:.2f}", *cells)
    table("Decisió a 5 pp", "Escenari", "M+", "M−", "n", "Potència (%)", "A n=800 (%)")
    for label, (a, b), alpha in (
        ("10–15%, rho=0", counts(.10, .05, 0), .05),
        ("10–15%, disjunts", (6450, 4300), .05),
        ("10–15%, disjunts, 10 proves", (6450, 4300), .005),
        ("40–45%, disjunts", (19350, 17200), .05),
    ):
        grid = range(1, 1201) if alpha == .05 and b <= 4300 else GRID
        n, w = first_size(a, b, alpha, grid)
        row(label, a, b, n, pct(w), pct(power(800, a, b, alpha)))
    # Totes les taules 2×2 amb marginals 15% i 10%, inclosos els extrems.
    worst, overlap = min((power(809, 6450-h, 4300-h), h) for h in range(4301))
    print(f"\nA n=809, potència mínima {pct(worst)}% amb {overlap} comuns.")
    print(f"\nAmb 200 discordants, calen {critical(809, 200)} favorables"
          f" ({critical(809, 200, .005)} amb deu proves).")


def check_math():
    # Comprovació independent de la recurrència i les dues cues amb enters.
    for t, s, n in [(19, 13, 11), (20, 2, 4), (30, 15, 15), (10, 10, 10)]:
        probs = dict(distribution(t, s, n))
        for x in range(n+1):
            expected = math.comb(s, x)*math.comb(t-s, n-x)/math.comb(t, n)
            assert abs(probs.get(x, 0) - expected) < 1e-12
            assert abs(survival(t, s, n, x) - sum(v for i, v in probs.items() if i >= x)) < 1e-12
    assert wilson(430, N) == (.01, .01)
    assert abs(power(N, 100, 90)-1) < 1e-9
    assert power(800, 4300, 4300)*2 <= .05


# Cada enter representa un membre. En sumar-los, cada bloc de 16 bits
# compta un artista. El sisè bloc compta els positius comuns del primer parell.
FLAGS = tuple(1 << (16*i) for i in range(K+1))


def decode(total):
    return tuple((total >> (16*i)) & 65535 for i in range(K+1))


def panel(size, totals, mix, rng):
    """Marginals fixades, una part amb seguiments niats i la resta independent."""
    split = round(mix*size)
    people = [0]*size
    for flag, total in zip(FLAGS[:K], totals, strict=True):
        if not 0 <= total <= size:
            raise ValueError("Estrat impossible amb les marginals fixades")
        shared = round(total*split/size)
        for i in range(shared):
            people[i] |= flag
        for i in rng.sample(range(split, size), total-shared):
            people[i] |= flag
    return people


def frame(people, sensitivity=None, rng=None):
    observed = []
    for x in people:
        if sensitivity is not None:
            x = sum(f for f, s in zip(FLAGS, sensitivity) if x & f and rng.random() < s)
        observed.append(x + FLAGS[K] if x & FLAGS[0] and x & FLAGS[1] else x)
    return observed


def measure(draw, reps, n=None):
    perfect = flipped = tied = errors = wrong_call = 0
    for _ in range(reps):
        scores = draw()
        inversions = sum(scores[j] < scores[k] for j, k in PAIRS)
        errors += inversions
        perfect += all(scores[i] > scores[i+1] for i in range(K-1))
        flipped += scores[0] < scores[1]
        tied += scores[0] == scores[1]
        if n is not None and scores[0] < scores[1]:
            m = scores[0] + scores[1] - 2*scores[K]
            wrong_call += scores[1] - scores[K] >= critical(n, m)
    result = [pct(v/reps) for v in (perfect, flipped, tied)]
    result += [f"{errors/reps:.2f}", pct(wrong_call/reps) if n else "—"]
    return result


def trial(pool, n, reps, seed):
    rng = random.Random(seed)
    return measure(lambda: decode(sum(rng.sample(pool, n))), reps, n)


def ranking(args):
    table("Ordre estricte dels cinc (%)", "Pas (pp)", "Barreja", "rho12", *SIZES)
    for gap, mix in ((.01, .5), (.02, 0), (.02, .5), (.02, 1), (.05, .5)):
        totals = [round(N*(.06+i*gap)) for i in reversed(range(K))]
        pool = frame(panel(N, totals, mix, random.Random(SEED)))
        a, b = totals[0]/N, totals[1]/N
        rho = (decode(sum(pool))[K]/N - a*b)/math.sqrt(a*b*(1-a)*(1-b))
        row(round(gap*100), mix, f"{rho:.3f}",
            *(trial(pool, n, args.reps, SEED+n)[0] for n in SIZES))


def totals_for(size, rates):
    return [round(size*p) for p in rates]


def two_groups(args, fraction, rates):
    size = round(N*fraction)
    first = totals_for(size, rates)
    rest = [t-v for t, v in zip(totals_for(N, P), first)]
    rng = random.Random(SEED)
    return (panel(size, first, args.mix, rng), panel(N-size, rest, args.mix, rng))


def artist_draws(args):
    # Mostres independents de cada B. Les taules de probabilitats s'inverteixen
    # per evitar generar centenars de milers de membres a cada rèplica.
    rng = random.Random(SEED+11)
    laws = []
    scale = math.lcm(*args.b_sizes)
    for size, total in zip(args.b_sizes, totals_for(N, RARE)):
        pmf = sorted(distribution(size, total, args.n))
        xs = [x*(scale//size) for x, _ in pmf]  # enter per conservar empats
        cdf = list(accumulate(prob for _, prob in pmf))
        assert abs(cdf[-1]-1) < 1e-6
        cdf = [v/cdf[-1] for v in cdf]
        laws.append((xs, cdf))
    return lambda: tuple(xs[bisect_left(cdf, rng.random())] for xs, cdf in laws)


def biases(args):
    n = args.n
    table(f"Biaixos a n={n}", "Mostra", "Mitjanes (%)", "Ordre (%)",
          "2>1 (%)", "2=1 (%)", "Inversions", "Declara 2>1 (%)")

    def report(label, people, sensitivity=None):
        pool = frame(people, sensitivity, random.Random(SEED+1))
        means = " / ".join(pct(v/len(pool)) for v in decode(sum(pool))[:K])
        row(label, means, *trial(pool, n, args.reps, SEED+n))
        return pool

    base = panel(N, totals_for(N, P), args.mix, random.Random(SEED))
    report("Control", base)
    recent, older = two_groups(args, args.recent, args.recent_p)
    # Ordre aleatori dins de cada estrat temporal, amb els recents al davant.
    if n <= len(recent):
        report("a · prefix", recent)
    else:
        rng = random.Random(SEED+n)
        fixed = sum(frame(recent))
        others = frame(older)
        rest = n-len(recent)
        means = " / ".join(pct((a+b*rest/len(others))/n)
                           for a, b in zip(decode(fixed)[:K], decode(sum(others))))
        row("a · prefix", means, *measure(
            lambda: decode(fixed+sum(rng.sample(others, rest))), args.reps, n))
    _, public = two_groups(args, args.private, args.private_p)
    report("b · públics", public)
    report("c · sensibilitat comuna", base, [args.common]*K)
    positives = report("c · diferencial", base, args.sensitivity)
    _, active = two_groups(args, args.inactive, args.inactive_p)
    report("d · només actius", active)
    size = N-round(N*args.inactive)
    diluted = panel(size, totals_for(size, P), args.mix, random.Random(SEED))
    report("d · dilució", diluted + [0]*(N-size))
    rare = panel(N, totals_for(N, RARE), args.mix, random.Random(SEED))
    report("e · des d’A", rare)
    row("e · des de B", " / ".join(map(pct, RARE)),
        *measure(artist_draws(args), args.reps))
    for size in (N, args.b_sizes[0]):
        hits = round(N*RARE[0])
        print(f"\nMarc {size}, E[X]={n*hits/size:.3f}, P(X=0)={pct(mass(size,hits,n,0) if n<=size-hits else 0)}%.")

    # Mateixes respostes positives, dues veritats possibles per a les absències.
    table("Només positius", "Món", "p1 (%)", "p2 (%)", "Encert estricte 1 vs 2 (%)")
    for label, totals in (("Tots detectats", decode(sum(positives))),
                          ("Detecció parcial", totals_for(N, P))):
        rng = random.Random(SEED+n)
        delta = totals[0]-totals[1]
        correct = 0
        for _ in range(args.reps):
            scores = decode(sum(rng.sample(positives, n)))
            correct += (scores[0]-scores[1])*delta > 0
        row(label, pct(totals[0]/N), pct(totals[1]/N),
            pct(correct/args.reps) if delta else "empat real")


def costs(args):
    table("Cost il·lustratiu", "Esquema", "Accions", "Hores actives", "Dies amb activitat")
    for label, amount in (
        ("Individual", args.setup + args.n*args.artists*args.check),
        ("Seguïts", args.setup + args.n*args.pages),
        ("Agregat", args.artists*args.aggregate),
    ):
        actions = math.ceil(amount)
        row(label, actions, f"{actions/args.speed/3600:.3f}",
            math.ceil(actions/min(args.limit, math.floor(86400*args.speed))))


def options():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--section", choices=("all", "precision", "power", "rank", "bias", "cost"), default="all")
    for key, value in dict(n=800, reps=2500, artists=5, setup=0, limit=1000).items():
        parser.add_argument("--"+key, type=int, default=value)
    for key, value in dict(mix=.5, recent=.20, private=.30, inactive=.20, common=.70,
                           speed=1., check=1., pages=3., aggregate=1.).items():
        parser.add_argument("--"+key, type=float, default=value)
    parser.add_argument("--b-sizes", nargs=K, type=int, default=[799000, 200000, 400000, 120000, 60000])
    for key, rates in (
        ("recent-p", [.07, .17, .08, .13, .06]),
        ("private-p", [.28, .04, .16, .04, .06]),
        ("sensitivity", [.55, .95, .75, .95, .80]),
        ("inactive-p", [.22, .02, .08, .02, .02]),
    ):
        parser.add_argument("--"+key, type=float, nargs=K, default=rates)
    a = parser.parse_args()
    if min(a.n, a.reps, a.artists, a.limit, a.pages, a.check, a.aggregate) <= 0 or a.setup < 0 or a.speed*86400 < 1:
        parser.error("Calen mides i costos positius, almenys una acció/dia i preparació >= 0")
    if a.section in ("bias", "all"):
        if not all(0 < round(N*r) < N for r in (a.recent, a.private, a.inactive)):
            parser.error("Cada estrat ha de contenir entre 1 i N−1 membres")
        if not all(0 <= p <= 1 for p in (a.mix, a.common, *a.recent_p, *a.private_p,
                                        *a.inactive_p, *a.sensitivity)):
            parser.error("Les probabilitats han d'estar entre 0 i 1")
        if a.n > N-max(round(N*a.private), round(N*a.inactive)) or any(
                b < max(a.n, round(N*p)) for b, p in zip(a.b_sizes, RARE)):
            parser.error("La mostra o la intersecció no cap en algun marc")
    return a


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    args = options()
    check_math()
    for name, run in (("precision", precision), ("power", planning),
                      ("rank", ranking), ("bias", biases), ("cost", costs)):
        if args.section in ("all", name):
            if name in ("precision", "power"):
                run()
            else:
                run(args)
