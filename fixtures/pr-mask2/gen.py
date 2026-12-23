import re
ks = [k for k in re.findall(r'^def (\w+)\(\):', open('m.py').read(), re.M)]
s = "on: push\njobs:\n"
for k in ks:
    s += f"  {k}:\n    runs-on: ubuntu-latest\n    steps:\n      - uses: actions/checkout@v5\n      - {{run: python3 m.py {k}}}\n"
s += '''  names:
    runs-on: ubuntu-latest
    steps:
      - {uses: actions/checkout@v5}
      - {id: a, run: "echo '::add-mask::na%25me/1'; echo 'na%me/1' > f; echo \\"o=$(cat f)\\" >> $GITHUB_OUTPUT; echo 'E=na%me/1' >> $GITHUB_ENV"}
      - {name: "N ${{ steps.a.outputs.o }}", run: "echo '@@n1'; sleep 0.3; echo ${{ steps.a.outputs.o }}; echo \\"::group::g $(sed 's/%/%25/g' f)\\"; echo in; echo '::endgroup::'"}
      - {run: "echo '@@n2'; sleep 0.3; set -x; echo \\"$E\\"; echo \\"$E x\\""}
      - {if: always(), working-directory: "x/${{ steps.a.outputs.o }}", run: "echo '@@n3'"}
      - {if: always(), run: "echo '@@n4'; sleep 0.3; echo ${{ fromJSON(steps.a.outputs.o) }}"}
'''
open('.github/workflows/w.yml', 'w').write(s)
