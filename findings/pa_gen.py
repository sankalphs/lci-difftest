#!/usr/bin/env python3
"""PA: on.push filter patterns against non-ASCII names (escape classes, classes, quantifiers, order of the
3000-file cut). Writes fixtures/pa-* (one workflow per pattern + ctl.yml) with an xm.json for findings/xm_tool.py.

  python findings/pa_gen.py            # writes pa-uni, pa-ubr, pa-ord
  python findings/pa_tool.py all <fx>  # pub, win, wsl, gh, cmp (sequential)
"""
import json, os, shutil

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

KELVIN, NBSP, EMSP, IDSP, BOM = '\u212a', '\u00a0', '\u2003', '\u3000', '\ufeff'


def q(s):
    return "'" + s.replace("'", "''") + "'"


def wf(name, on):
    return (f'name: {name}\non:\n  push:\n{on}jobs:\n  j:\n    runs-on: ubuntu-latest\n    steps:\n'
            f'      - run: echo "DIFF::{name}=ran"\n')


def lst(key, pats):
    return f'    {key}: [{", ".join(q(p) for p in pats)}]\n'


def fixture(name, wfs, refs, base):
    d = os.path.join(ROOT, 'fixtures', name)
    shutil.rmtree(d, ignore_errors=True)
    w = os.path.join(d, '.github', 'workflows')
    os.makedirs(w)
    files = dict(wfs)
    files['ctl'] = ''
    for k, on in files.items():
        with open(os.path.join(w, k + '.yml'), 'w', encoding='utf-8', newline='\n') as f:
            f.write(wf(k, on))
    with open(os.path.join(d, 'README.md'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(f'# {name}\n\nPA filter fixture; publish with findings/pa_tool.py (not harness/difftest.py).\n')
    json.dump({'base': base, 'refs': refs}, open(os.path.join(d, 'xm.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)


def P(*p):
    return lst('paths', p)


def B(*p):
    return lst('branches', p)


def T(*p):
    return lst('tags', p)


# ---- pa-uni: one branch push that adds one file per case directory
UNI = {
    # \w \W against non-ASCII (Go: ASCII only; .NET: Unicode)
    'w_e': (P(r'w1/\w.txt'), 'w1/é.txt'),
    'w_ss': (P(r'w2/\w.txt'), 'w2/ß.txt'),
    'w_kel': (P(r'w3/\w.txt'), f'w3/{KELVIN}.txt'),
    'w_pc': (P(r'w4/a\wb.txt'), 'w4/a\u203fb.txt'),
    'w_mn': (P(r'w5/e\w.txt'), 'w5/e\u0301.txt'),
    'w_nd': (P(r'w6/\w.txt'), 'w6/\u0663.txt'),
    'wn_e': (P(r'wn1/\W.txt'), 'wn1/é.txt'),
    'wn_emo1': (P(r'wn2/\W.txt'), 'wn2/😀.txt'),
    'wn_emo2': (P(r'wn3/\W\W.txt'), 'wn3/😀.txt'),
    # \d \D
    'd_ar': (P(r'd1/\d.txt'), 'd1/\u0663.txt'),
    'd_fw': (P(r'd2/\d.txt'), 'd2/\uff11.txt'),
    'dn_ar': (P(r'dn1/\D.txt'), 'dn1/\u0663.txt'),
    # \s \S
    's_nbsp': (P(r's1/a\sb.txt'), f's1/a{NBSP}b.txt'),
    's_emsp': (P(r's2/a\sb.txt'), f's2/a{EMSP}b.txt'),
    's_idsp': (P(r's3/a\sb.txt'), f's3/a{IDSP}b.txt'),
    's_bom': (P(r's4/a\sb.txt'), f's4/a{BOM}b.txt'),
    'sn_nbsp': (P(r'sn1/a\Sb.txt'), f'sn1/a{NBSP}b.txt'),
    # \b \B
    'b_e': (P(r'b1/\bé.txt'), 'b1/é.txt'),
    'bn_xe': (P(r'b2/x\Bé.txt'), 'b2/xé.txt'),
    'b_ctl': (P(r'b3/\bx.txt'), 'b3/x.txt'),
    # classes
    'c_neg_emo1': (P('c1/[^a].txt'), 'c1/😀.txt'),
    'c_neg_emo2': (P('c2/[^a][^a].txt'), 'c2/😀.txt'),
    'c_slash': (P('cs/a[/]b.txt'), 'cs/a/b.txt'),
    'c_negslash': (P('cn/a[^x]b.txt'), 'cn/a/b.txt'),
    'c_negempty': (P('ce/[^].txt'), 'ce/x.txt'),
    'c_dashend': (P('cd1/[a-].txt'), 'cd1/-.txt'),
    'c_dashstart': (P('cd2/[-a].txt'), 'cd2/-.txt'),
    'c_Az': (P('cz/[A-z].txt'), 'cz/_.txt'),
    'c_plus': (P('cp/[ab]+.txt'), 'cp/abba.txt'),
    # quantifier after **/ (lci: Go nested repetition -> unknown)
    'dsq_plus': (P('pp/**/+zz.txt'), 'pp/q.txt'),
    'dsq_q': (P('pq/**/?zz.txt'), 'pq/q.txt'),
    # escapes, negation
    'esc_e': (P(r'ee/\é.txt'), 'ee/é.txt'),
    'esc_bang': (P(r'\!pa.txt'), '!pa.txt'),
    'bang_only': (P('!'), None),
    'bang_tail': (P('bt/**', '!'), 'bt/x.txt'),
    'esc_xbrace': (P(r'e1/\x{32}.txt'), 'e1/2.txt'),
    'esc_12': (P(r'e2/a\12.txt'), 'e2/a.txt'),
    'esc_z': (P(r'e3/a.txt\z'), 'e3/a.txt'),
    'esc_A': (P(r'\Ae4/a.txt'), 'e4/a.txt'),
    # glob-like directory names
    'gl_esc1': (P(r'gl1/\[x]/a.txt'), 'gl1/[x]/a.txt'),
    'gl_plain': (P('gl2/[x]/a.txt'), 'gl2/[x]/a.txt'),
    'gl_rbr': (P('gl3/x]/a.txt'), 'gl3/x]/a.txt'),
    'gl_esc2': (P(r'gl4/\[x\]/a.txt'), 'gl4/[x]/a.txt'),
    # trailing NBSP in the pattern (trimmed?)
    'nbsp_tail': (P(f'nb/x.txt{NBSP}'), 'nb/x.txt'),
    # Unicode case fold controls (GitHub filters are case-sensitive)
    'f_kel': (P('k1/k.txt'), f'k1/{KELVIN}.txt'),
    'f_ss': (P('k2/ss.txt'), 'k2/ß.txt'),
    'f_longs': (P('k3/s.txt'), 'k3/ſ.txt'),
    'f_Eacute': (P('k4/é.txt'), 'k4/É.txt'),
}

# ---- pa-ubr: branch / tag names
UBR_BR = ['fx/pa-ubr-é1', 'fx/pa-ubr-\u0663', f'fx/pa-ubr-{KELVIN}']
UBR = {
    'bw_e': B(r'fx/pa-ubr-\w1'),
    'bwn_e': B(r'fx/pa-ubr-\W1'),
    'bb_e': B(r'fx/pa-ubr-\bé1'),
    'bd_ar': B(r'fx/pa-ubr-\d'),
    'bdn_ar': B(r'fx/pa-ubr-\D'),
    'bw_kel': B(r'fx/pa-ubr-\w'),
    'bf_kel': B('fx/pa-ubr-k'),
    'tw_e': T(r'pa-ubr-\w1'),
    'tb_e': T(r'pa-ubr-\bé1'),
}


# ---- pa-ref2: where GitHub's refusal of class / quantifier / escape forms starts
REF2 = {
    'r_negslash': (P('r2/[^/].txt'), 'r2/x.txt'),
    'r_slashmid': (P('r3/[a/b].txt'), 'r3/a.txt'),
    'r_dashonly': (P('r4/[-].txt'), 'r4/-.txt'),
    'r_starslq': (P('r6/*/?x.txt'), 'r6/a/x.txt'),
    'r_slq': (P('r7/a/?x.txt'), 'r7/a/x.txt'),
    'r_slplus': (P('r8/a/+x.txt'), 'r8/a/x.txt'),
    'r_esc_us': (P(r'r11/\_.txt'), 'r11/_.txt'),
    'r_esc_sp': (P(r'r12/a\ b.txt'), 'r12/a b.txt'),
    'r_esc_dash': (P(r'r13/a\-b.txt'), 'r13/a-b.txt'),
    'r_esc_slash': (P(r'r14/a\/b.txt'), 'r14/a/b.txt'),
    'r_esc_tilde': (P(r'r15/a\~b.txt'), 'r15/a~b.txt'),
    'r_esc_hash': (P(r'r16/a\#b.txt'), 'r16/a#b.txt'),
    'r_negdash': (P('r20/[^-a].txt'), 'r20/x.txt'),
    'r_rangedash': (P('r21/[a-c-].txt'), 'r21/-.txt'),
    'r_dot': (P('r24/[.]x.txt'), 'r24/.x.txt'),
    'r_star': (P('r25/[*]x.txt'), 'r25/ax.txt'),
    'r_qm': (P('r26/[?]x.txt'), 'r26/ax.txt'),
    'r_plus': (P('r27/[+]x.txt'), 'r27/+x.txt'),
    'r_space': (P('r28/[ ]x.txt'), 'r28/ x.txt'),
    'r_negneg': (P('r30/[^^]x.txt'), 'r30/ax.txt'),
    'r_caret': (P('r31/[a^]x.txt'), 'r31/^x.txt'),
    'r_paren': (P('r32/(a)?x.txt'), 'r32/(ax.txt'),
    'r_escq': (P(r'r33/a\.?x.txt'), 'r33/ax.txt'),
    'r_dsplus': (P('r34/**+x.txt'), 'r34/q.txt'),
    'br_dash': (B('fx/pa-r2[a-]'), None),
    'br_dsq': (B('fx/**/?x'), None),
    'br_esce': (B(r'fx/pa-\é'), None),
    'tg_slash': (T('pa-[/]'), None),
}


# ---- pa-min-cls: minimal repro of the refused class / quantifier / escape forms
MINCLS = {
    'm_negslash': (P('m1/[^/].txt'), 'm1/x.txt'),
    'm_us': (P('m2/[_]x.txt'), 'm2/_x.txt'),
    'm_dotdig': (P('m3/v[0-9.].txt'), 'm3/v1.txt'),
    'm_dashend': (P('m4/[a-].txt'), 'm4/-.txt'),
    'm_dsq': (P('m5/**/?x.txt'), 'm5/q.txt'),
    'm_esce': (P(r'm6/\é.txt'), 'm6/é.txt'),
    'm_ok_alnum': (P('m7/[a-z0-9].txt'), 'm7/x.txt'),
    'm_br_cls': (B('fx/pa-min-cls[-_]p'), None),
}


FOLD = {
    'fb_ss': (B('fx/pa-fold-ss'), None),
    'fb_az': (B('fx/pa-fold-[a-z]'), None),
    'fb_naz': (B('fx/pa-fold-[^a-z]'), None),
    'fb_ctl': (B('fx/pa-fold-*'), None),
    'fp_az': (P('f1/[a-z].txt'), 'f1/é.txt'),
    'fp_naz': (P('f2/[^a-z].txt'), 'f2/é.txt'),
}


def main():
    refs = [{'kind': 'branch', 'ref': 'fx/pa-fold-ß', 'ops': [['w', f, 'x\n'] for (_, f) in FOLD.values() if f]}]
    fixture('pa-fold', {k: v[0] for k, v in FOLD.items()}, refs, 'fx/pa-fold-base')
    refs = [{'kind': 'branch', 'ref': 'fx/pa-min-cls-p', 'ops': [['w', f, 'x\n'] for (_, f) in MINCLS.values() if f]}]
    fixture('pa-min-cls', {k: v[0] for k, v in MINCLS.items()}, refs, 'fx/pa-min-cls-base')
    refs = [{'kind': 'branch', 'ref': 'fx/pa-ref2-p', 'ops': [['w', f, 'x\n'] for (_, f) in REF2.values() if f]}]
    fixture('pa-ref2', {k: v[0] for k, v in REF2.items()}, refs, 'fx/pa-ref2-base')
    refs = [{'kind': 'branch', 'ref': 'fx/pa-uni-p',
             'ops': [['w', f, 'x\n'] for (_, f) in UNI.values() if f]}]
    fixture('pa-uni', {k: v[0] for k, v in UNI.items()}, refs, 'fx/pa-uni-base')
    refs = [{'kind': 'branch', 'ref': b, 'ops': [['w', 'r.txt', b + '\n']]} for b in UBR_BR]
    refs.append({'kind': 'tag', 'ref': 'pa-ubr-é1', 'ops': [['w', 'r.txt', 'tag\n']]})
    fixture('pa-ubr', UBR, refs, 'fx/pa-ubr-base')
    # pa-ord: the 3000-file cut. Byte order vs case-folded order vs UTF-16 order.
    ORD = {
        'o_B': P('B.txt'), 'o_a0': P('a/f0000.txt'), 'o_alast': P('a/f2999.txt'),
        'o_emo': P('😀.txt'), 'o_z0': P('\uff5a/f0000.txt'), 'o_zlast': P('\uff5a/f2999.txt'),
    }
    refs = [
        {'kind': 'branch', 'ref': 'fx/pa-ord-case', 'ops': [['w', 'B.txt', 'B\n'], ['many', 'a/f{:04d}.txt', 3000, 'x\n']]},
        {'kind': 'branch', 'ref': 'fx/pa-ord-u16', 'ops': [['w', '😀.txt', 'e\n'], ['many', '\uff5a/f{:04d}.txt', 3000, 'x\n']]},
    ]
    fixture('pa-ord', ORD, refs, 'fx/pa-ord-base')
    print('written')


if __name__ == '__main__':
    main()
