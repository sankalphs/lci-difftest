"""Writes fixtures/ph-regex: one step per matcher file (invalid patterns, .NET syntax, JSON forms)."""
import json,os,shutil
R=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'fixtures','')
def w(p,t):
    os.makedirs(os.path.dirname(p),exist_ok=True); open(p,'w',encoding='utf-8',newline='').write(t)
def P(rx,msg=1,**k): return dict({'regexp':rx,'message':msg},**k)
def M(*pats,**k): return dict({'severity':'notice','pattern':list(pats)},**k)
# id: (matcher or raw json text, lines)
inv={}; sem={}; js={}
def I(i,rx,line='zz'): inv[i]=(M(P(rx,0)),line)
I('i_plusplus','^i_plusplus a++$','i_plusplus aa')
I('i_starstar','^i_starstar a**$','i_starstar aa')
I('i_leadstar','*i_leadstar$','i_leadstar')
I('i_altstar','^i_altstar(?:a|*)$','i_altstar*')
I('i_range','^i_range [b-a]$')
I('i_pynamed','^i_pynamed (?P<n>\\w+)$','i_pynamed word')
I('i_name','^i_name (?<1a>\\w+)$','i_name word')
I('i_nameempty','^i_nameempty (?<>\\w+)$','i_nameempty word')
I('i_plL','^i_plL \\pL+$','i_plL abc')
I('i_greek','^i_greek \\p{Greek}+$','i_greek αβ')
I('i_ungreedy','(?U)^i_ungreedy a+$','i_ungreedy aa')
I('i_xbrace','^i_xbrace \\x{41}$','i_xbrace A')
I('i_x4','^i_x4 \\x4$','i_x4 x')
I('i_u12','^i_u12 \\u12$')
I('i_qrev','^i_qrev a{3,1}$','i_qrev aaa')
I('i_backref','^i_backref (?<a>x)\\k<b>$')
I('i_clsrange','^i_clsrange [a-\\d]$','i_clsrange 5')
I('i_posixopen','^i_posixopen [[:alpha:]$')
I('i_cond','^i_cond (?(9)a|b)$','i_cond b')
I('i_ctrl','^i_ctrl \\c$')
I('i_flag','(?q)^i_flag$','i_flag')
def V(i,rx,line,msg=1): sem[i]=(M(P(rx,msg)),line)
V('s_esc','^\\e\\[31m(s_esc .*)\\e\\[0m$','\x1b[31ms_esc red\x1b[0m')
V('s_bigZ','^(s_bigZ .*)\\Z','s_bigZ end')
V('s_smallz','^(s_smallz .*)\\z','s_smallz end')
V('s_G','\\G(s_G .*)$','s_G anchor')
V('s_atomic','^(s_atomic (?>a+)b)$','s_atomic aab')
V('s_atomicno','^(s_atomicno (?>a+)ab)$','s_atomicno aab')
V('s_comment','^(s_comment(?# the text) .*)$','s_comment x')
V('s_xmode','(?x)^( s_xmode \\s \\w+ ) $ # tail','s_xmode word')
V('s_nmode','(?n)^s_nmode (a) (?<m>.*)$','s_nmode a s_nmode_named')
V('s_dup','^(?:A:(?<m>.*)|B:(?<m>.*))$','B:s_dup second')
V('s_bal','^(s_bal (?:(?<o>\\()|(?<-o>\\))|[^()])*(?(o)(?!)))$','s_bal (a(b)c)')
V('s_count','^(s_count x{1,2000})$','s_count xxxx')
V('s_countn','^(s_countn (?:x{1,500}y){1,3})$','s_countn xxxy')
V('s_block','^(s_block \\p{IsBasicLatin}+)$','s_block abc')
V('s_cyr','^(s_cyr \\p{IsCyrillic}+)$','s_cyr привет')
V('s_lu','^(s_lu \\p{Lu}\\p{Ll}+)$','s_lu Été')
V('s_q','^(s_q \\q\\i)$','s_q qi')
V('s_us','^(s\\_us .*)$','s_us x')
V('s_bs','^(s_bs[\\b]x)$','s_bs\x08x')
V('s_ctl','^(s_ctl \\cA)$','s_ctl \x01')
V('s_oct','^(s_oct \\101)$','s_oct A')
V('s_nul','^(s_nul \\0?x)$','s_nul x')
V('s_back','^(s_back (["\']).*\\2)$','s_back "q"')
V('s_look','^(s_look (?=x).*)$','s_look xyz')
V('s_lookb','^(s_lookb [a-z]+(?<!no)\\d+)$','s_lookb yes1')
V('s_wordi','^(s_wordi \\w+)$','s_wordi İ')
V('s_foldcls','(?i)^(s_foldcls [k])$','s_foldcls \u212a')
V('s_foldcls2','(?i)^(s_foldcls2 [^k])$','s_foldcls2 \u212a')
V('s_foldi','(?i)^(s_foldi i)$','s_foldi İ')
V('s_subneg','^(s_subneg [\\w-[\\d_]]+)$','s_subneg abc')
V('s_dash','^(s_dash [\\w-.]+)$','s_dash a-b.c')
V('s_clsw','^(s_clsw [^\\W\\d]+)$','s_clsw abc')
V('s_nots','^(s_nots [^\\S]x)$','s_nots \x0bx')
V('s_nots2','^(s_nots2 [\\S]+)$','s_nots2 a\x0bb')
V('s_quote','^(s_quote \\Qa.b\\E)$','s_quote a.b')
V('s_quote2','^(s_quote2 \\Qab\\E)$','s_quote2 QabE')
V('s_grp0','^s_grp0 (.*)$','s_grp0 whole',0)
V('s_nogrp','^s_nogrp (?:(x)|(y)) (s_nogrp.*)$','s_nogrp y s_nogrp msg',3)
V('s_loopcap','^(?:(s_loopcapa)|(,)|(s_loopcapb))+$','s_loopcapa,s_loopcapb',1)
V('s_trail','^(s_trail .*)$','s_trail blanks   ')
V('s_lead','^s_lead(.*)$','s_lead   s_lead_inner')
V('s_tab','^(s_tab .*)$','s_tab a\tb\tc')
V('s_unterm','^(s_unterm .*)$','s_unterm no newline')
V('s_long','^(s_long x*)','s_long '+'x'*9000)
V('s_sup','^(s_sup \\uD83D\\uDE00)$','s_sup \U0001F600')
V('s_dots','^(s_dots ..)$','s_dots \U0001F600')
def J(i,d,line=None):
    js[i]=(d,line or i+' text')
def rx(i): return '^('+i+' .*)$'
J('j_twice',M({'regexp':'^(j_twice) (.*)$','file':1,'message':2},{'regexp':'^(.*)$','file':1}),'j_twice x\nmain')
J('j_twicemsg',M(P(rx('j_twicemsg')),P('^(.*)$')),'j_twicemsg x\nmain')
J('j_range',M(P(rx('j_range'),2)))
J('j_rangeline',M(P(rx('j_rangeline'),1,line=4)))
J('j_neg',M(P(rx('j_neg'),1,line=-1)))
J('j_loopnomsg',M(P(rx('j_loopnomsg')),{'regexp':'^\\s+(\\d+)$','line':1,'loop':True}))
J('j_loopfirst',M(dict(P(rx('j_loopfirst')),loop=True),{'regexp':'^x$'}))
J('j_defsev',M(P(rx('j_defsev')),severity='info'))
J('j_defsevU',M(P(rx('j_defsevU')),severity='WARNING'))
J('j_defsevsp',M(P(rx('j_defsevsp')),severity=' error'))
J('j_defsevE',M(P(rx('j_defsevE')),severity=''))
J('j_dupowner','{"problemMatcher":[{"owner":"j_dupowner","pattern":[{"regexp":"^(j_dupowner .*)$","message":1}]},{"owner":"J_DUPOWNER","pattern":[{"regexp":"^(j_dupowner .*)$","message":1}]}]}')
J('j_ownernum','{"problemMatcher":[{"owner":7,"severity":"notice","pattern":[{"regexp":"^(j_ownernum .*)$","message":1}]}]}')
J('j_ownerbool','{"problemMatcher":[{"owner":true,"severity":"notice","pattern":[{"regexp":"^(j_ownerbool .*)$","message":1}]}]}')
J('j_ownerobj','{"problemMatcher":[{"owner":{"a":1},"severity":"notice","pattern":[{"regexp":"^(j_ownerobj .*)$","message":1}]}]}')
J('j_rxnum','{"problemMatcher":[{"owner":"j_rxnum","severity":"notice","pattern":[{"regexp":5,"message":0}]}]}','j_rxnum 5')
J('j_rxmiss','{"problemMatcher":[{"owner":"j_rxmiss","severity":"notice","pattern":[{"message":0}]}]}','j_rxmiss 5')
J('j_loop1','{"problemMatcher":[{"owner":"j_loop1","severity":"notice","pattern":[{"regexp":"^j_loop1$"},{"regexp":"^(j_l1 .*)$","message":1,"loop":1}]}]}','j_loop1\nj_l1 a\nj_l1 b')
J('j_loopstr','{"problemMatcher":[{"owner":"j_loopstr","severity":"notice","pattern":[{"regexp":"^j_loopstr$"},{"regexp":"^(j_ls .*)$","message":1,"loop":"True"}]}]}','j_loopstr\nj_ls a\nj_ls b')
J('j_loopyes','{"problemMatcher":[{"owner":"j_loopyes","severity":"notice","pattern":[{"regexp":"^j_loopyes$"},{"regexp":"^(j_ly .*)$","message":1,"loop":"yes"}]}]}','j_loopyes\nj_ly a\nj_ly b')
J('j_loopnull','{"problemMatcher":[{"owner":"j_loopnull","severity":"notice","pattern":[{"regexp":"^(j_loopnull .*)$","message":1,"loop":null}]}]}')
J('j_idxfloat','{"problemMatcher":[{"owner":"j_idxfloat","severity":"notice","pattern":[{"regexp":"^(j_idxfloat .*)$","message":1.0}]}]}')
J('j_idxhalf','{"problemMatcher":[{"owner":"j_idxhalf","severity":"notice","pattern":[{"regexp":"^(j_idxhalf .*)$","message":1,"line":1.5}]}]}')
J('j_idxtext','{"problemMatcher":[{"owner":"j_idxtext","severity":"notice","pattern":[{"regexp":"^(j_idxtext .*)$","message":1,"line":"x"}]}]}')
J('j_idxempty','{"problemMatcher":[{"owner":"j_idxempty","severity":"notice","pattern":[{"regexp":"^(j_idxempty .*)$","message":1,"line":""}]}]}')
J('j_idxnull','{"problemMatcher":[{"owner":"j_idxnull","severity":"notice","pattern":[{"regexp":"^(j_idxnull .*)$","message":1,"line":null}]}]}')
J('j_idxtrue','{"problemMatcher":[{"owner":"j_idxtrue","severity":"notice","pattern":[{"regexp":"^(j_idxtrue .*)$","message":true}]}]}')
J('j_keycase','{"PROBLEMMATCHER":[{"Owner":"j_keycase","SEVERITY":"notice","Pattern":[{"RegExp":"^(j_keycase .*)$","Message":1}]}]}')
J('j_dupkey','{"problemMatcher":[{"owner":"j_dupkey","severity":"notice","pattern":[{"regexp":"^(nothing .*)$","regexp":"^(j_dupkey .*)$","message":1}]}]}')
J('j_duppm','{"problemMatcher":[{"owner":"j_duppm","severity":"notice","pattern":[{"regexp":"^(j_duppm .*)$","message":1}]}],"problemMatcher":[{"owner":"j_duppm2","severity":"warning","pattern":[{"regexp":"^(j_duppm .*)$","message":1}]}]}')
J('j_patobj','{"problemMatcher":[{"owner":"j_patobj","severity":"notice","pattern":{"regexp":"^(j_patobj .*)$","message":1}}]}')
J('j_patnull','{"problemMatcher":[{"owner":"j_patnull","severity":"notice","pattern":[null]}]}')
J('j_pmnull','{"problemMatcher":[null]}')
J('j_pmnul2','{"problemMatcher":null}')
J('j_array','[]')
J('j_empty','')
J('j_null','null')
J('j_unk','{"$schema":"x","problemMatcher":[{"owner":"j_unk","source":"s","applyTo":"all","fileLocation":["relative","${workspaceFolder}"],"severity":"notice","pattern":[{"regexp":"^(j_unk .*)$","message":1,"endLine":1,"kind":"location"}]}]}')
def esc(s): return s
def step(i,d,extra=''):
    return f'''      - id: {i}
        continue-on-error: true
        run: |
          echo "::add-matcher::.github/m/{i}.json"
          cat .github/l/{i}.txt
          echo
          echo "::remove-matcher owner={i}::"
'''
def job(name,cases,fx):
    s=f'''  {name}:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
'''
    for i,(d,l) in cases.items():
        if not isinstance(d,str):
            d=dict({'owner':i},**d); d=json.dumps({'problemMatcher':[d]},ensure_ascii=True)
        w(f'{R}{fx}/.github/m/{i}.json',d); w(f'{R}{fx}/.github/l/{i}.txt',l+('' if i=='s_unterm' else '\n'))
        s+=step(i,d)
    s+='''      - if: always()
        run: |
'''
    for i in cases: s+=f'          echo "DIFF::{i}=${{{{ steps.{i}.outcome }}}}"\n'
    return s
def chunk(d,n):
    k=list(d); return [{x:d[x] for x in k[a:a+n]} for a in range(0,len(k),n)]
fx='ph-regex'; shutil.rmtree(R+fx,ignore_errors=True)
y='on: push\njobs:\n'+job('inv',inv,fx)
for n,c in enumerate(chunk(sem,35)): y+=job('sem%d'%(n+1),c,fx)
y+=job('js',js,fx)
w(R+fx+'/.github/workflows/w.yml',y); w(R+fx+'/main','x\n')
print(len(inv),len(sem),len(js))
