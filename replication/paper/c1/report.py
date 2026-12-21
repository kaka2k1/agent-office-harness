"""C1 analysis exactly as frozen in PLAN.md. Usage: python3 report.py [snapshot.json] -> c1_results.tex, c1_results.json"""
import collections, json, random, subprocess as sp, sys
from pathlib import Path as P

base = P(__file__).resolve().parent
models = {'llama3.1:8b': 'Llama 3.1 8B', 'mistral-nemo:12b': 'Mistral NeMo 12B', 'gemma3:12b': 'Gemma 3 12B'}
SEED = 43
POLICIES = ('D0', 'P', 'R', 'E6', 'G', 'E7')
keys = (base / 'eval.ids' if (base / 'eval.ids').exists() else base / 'eval_ids.txt').read_text().split()
assert len(keys) == len(set(keys)) == 150


def load():
    if len(sys.argv) > 1:
        return json.loads(P(sys.argv[1]).read_text())
    raw = sp.check_output(['ssh', '-oBatchMode=yes', '-oConnectTimeout=12', 'ubuntu-ts',
                           'cd agent_office_phong/confirm && sha256sum -c --quiet manifest && python3 -'],
                          input=(base / 'snapshot.py').read_bytes(), timeout=120)
    return json.loads(raw)


def outcomes(data, m, pol):
    rows = {x['id']: x for x in data['scores'][f'{SEED}-{m}-' + ('D0' if pol == 'P' else pol)]}
    assert set(rows) == set(keys), (m, pol)
    out = {}
    for k, x in rows.items():
        acc = x['public_gate'] if pol == 'P' else x['accepted']
        strict = x['grade'] == 0 and x['plus'] in (None, 0)
        orig = x['grade'] == 0
        out[k] = dict(acc=acc, strict=strict, orig=orig, sap=acc and strict, oap=acc and orig,
                      fa=acc and not strict, fr=strict and not acc, tok=x['input'] + x['output'],
                      err=bool(x['error']), wall=x['runtime'] or 0.0)
    return out


def boot(fn, task_keys, draws=10000):
    rng = random.Random(20261221)
    n = len(task_keys)
    return [fn([task_keys[rng.randrange(n)] for _ in range(n)]) for _ in range(draws)]


def pct(xs, q):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, max(0, int(round(q * (len(xs) - 1)))))]


def analyse(data, task_keys):
    o = {(m, p): outcomes(data, m, p) for m in models for p in POLICIES}
    n = 3 * len(task_keys)

    def rate(pol, field, ks):
        return 100.0 * sum(o[(m, pol)][k][field] for m in models for k in ks) / (3 * len(ks))

    hyps = [('H1', 'R', 'P', 'sap', 0.0, 'greater'),
            ('H2', 'E7', 'R', 'sap', -5.0, 'greater'),
            ('H3', 'E6', 'R', 'fa', 0.0, 'less')]
    res = []
    for name, a, b, field, bound, side in hyps:
        est = rate(a, field, task_keys) - rate(b, field, task_keys)
        draws = boot(lambda ks: rate(a, field, ks) - rate(b, field, ks), task_keys)
        p = (sum(d <= bound for d in draws) if side == 'greater' else sum(d >= bound for d in draws)) / len(draws)
        res.append(dict(name=name, a=a, b=b, field=field, bound=bound, side=side, est=est,
                        lo=pct(draws, 0.025), hi=pct(draws, 0.975), p=max(p, 1 / len(draws))))
    # Holm
    order = sorted(range(len(res)), key=lambda i: res[i]['p'])
    running = 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (len(res) - rank) * res[i]['p']))
        res[i]['p_holm'] = running
        res[i]['reject'] = running < 0.05
    table = {}
    for m in models:
        for pol in POLICIES:
            v = [o[(m, pol)][k] for k in task_keys]
            table[(m, pol)] = dict(sap=sum(x['sap'] for x in v), oap=sum(x['oap'] for x in v), strict=sum(x['strict'] for x in v),
                                   fa=sum(x['fa'] for x in v), fr=sum(x['fr'] for x in v), tok=sum(x['tok'] for x in v) / 1000,
                                   err=sum(x['err'] for x in v))
    pooled = {pol: dict(sap=rate(pol, 'sap', task_keys), oap=rate(pol, 'oap', task_keys), fa=rate(pol, 'fa', task_keys),
                        fr=rate(pol, 'fr', task_keys)) for pol in POLICIES}
    return res, table, pooled, n


def tex(res, table, pooled, sens, sens2=None):
    L = [r'\subsection{Preregistered confirmation on fresh tasks (C1)}\label{sec:c1}',
         r'The paired checks above were exploratory and reused tasks that had already been inspected. We therefore froze a confirmatory plan (C1) before generating any output. C1 excluded all 185 task identifiers used in earlier function-synthesis experiments and took the next 150 eligible sanitised MBPP tasks in the original shuffle order. None of the ten unused HumanEval tasks passed the reference and stub checks. In addition to the withheld MBPP assertions we graded every final module with the EvalPlus MBPP+ suite~\citep{liu2023evalplus}, which adds many generated inputs per task. A run counts as a strict accepted pass if the policy accepted it and it passed both withheld suites. Policy code, models, prompts and the harness were byte-identical to the paired checks. Because earlier seeds 43 and 44 produced identical outcomes at temperature zero, C1 used one seed and treated tasks as the replication unit. The plan fixed three one-sided hypotheses pooled over the three models: one public-failure repair improves on the public-gated agent output (H1, R$-$P$>0$), direct synthesis with repair is non-inferior to R within 5 percentage points (H2, E7$-$R$>-5$), and the boundary-assertion probe lowers the false-acceptance rate (H3, E6$-$R$<0$). We resampled tasks with all three models (10,000 draws) and applied the Holm correction across the three tests.',
         r'\begin{table}[htbp]\centering\scriptsize\setlength{\tabcolsep}{4pt}\caption{C1 outcomes per model on 150 fresh MBPP tasks (one run per task). Strict accepted passes require acceptance and passing both the withheld MBPP assertions and MBPP+. Original-suite accepted passes ignore MBPP+. False accepts and false rejects use the strict oracle. Tokens are input plus output, in thousands; R and E6 include the D0 run they start from.}',
         r'\begin{tabular}{llrrrrrr}\toprule Model & Policy & Strict acc.\ passes & Orig.\ acc.\ passes & Strict passes & False acc. & False rej. & Tokens\\\midrule']
    for m, name in models.items():
        for pol in POLICIES:
            t = table[(m, pol)]
            L.append(f"{name} & {pol} & {t['sap']} & {t['oap']} & {t['strict']} & {t['fa']} & {t['fr']} & {t['tok']:.1f}\\\\")
        L.append(r'\addlinespace')
    L[-1] = r'\bottomrule\end{tabular}\end{table}'
    L.append(r'\begin{table}[htbp]\centering\footnotesize\caption{Preregistered C1 hypotheses, pooled over 450 model--task runs per policy. Differences in percentage points with 95\% task-bootstrap percentile intervals; $p$ values are one-sided bootstrap values against the stated bound, Holm-adjusted across H1--H3.}\begin{tabular}{llrrrrl}\toprule Hypothesis & Contrast & Outcome & Difference & 95\% interval & Holm $p$ & Verdict\\\midrule')
    lab = {'sap': 'strict acc.\\ pass', 'fa': 'false accept'}
    for r in res:
        bound = ('$>%g$' if r['side'] == 'greater' else '$<%g$') % r['bound']
        L.append(f"{r['name']} & {r['a']}$-${r['b']} ({bound}) & {lab[r['field']]} & {r['est']:+.1f} & [{r['lo']:+.1f}, {r['hi']:+.1f}] & {r['p_holm']:.4f} & {'supported' if r['reject'] else 'not supported'}\\\\")
    L.append(r'\bottomrule\end{tabular}\end{table}')
    pr = ', '.join(f"{p} {pooled[p]['sap']:.1f}\\,\\%" for p in POLICIES)
    L.append('Pooled strict accepted-pass rates were ' + pr + '. Without the one task whose prompt duplicated an earlier task (mb71), the three verdicts were ' +
             ', '.join(f"{r['name']} {'supported' if r['reject'] else 'not supported'} ({r['est']:+.1f})" for r in sens) + '.' + ('' if sens2 is None else ' Without the Gemma task whose generation failed with a deterministic server error (mb237, counted as a failed run), they were ' + ', '.join(f"{r['name']} {'supported' if r['reject'] else 'not supported'} ({r['est']:+.1f})" for r in sens2) + '.'))
    return '\n'.join(L) + '\n'


def main():
    data = load()
    expected = {f'{SEED}-{m}-{a}' for m in models for a in ('D0', 'G', 'E7', 'R', 'E6')}
    if not data['finished'] or set(data['scores']) != expected:
        print('incomplete', sorted(set(expected) - set(data['scores'])), data.get('progress'))
        return 1
    res, table, pooled, n = analyse(data, keys)
    sens, *_ = analyse(data, [k for k in keys if k != 'mb71'])
    sens2, *_ = analyse(data, [k for k in keys if k != 'mb237'])
    (base / 'c1_results.tex').write_text(tex(res, table, pooled, sens, sens2))
    (base / 'c1_results.json').write_text(json.dumps(dict(hypotheses=res, sensitivity=sens, sensitivity_mb237=sens2, pooled=pooled,
                                                          table={f'{m}|{p}': v for (m, p), v in table.items()}), indent=1))
    (base / 'c1_snapshot.json').write_text(json.dumps(data, sort_keys=True))
    for r in res:
        print(r)
    return 0


if __name__ == '__main__':
    sys.exit(main())
