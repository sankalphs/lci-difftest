# state A: the commit before (all green except the planted test_label)
printf 'export const rate = 2;\nexport const tax = (n) => n * rate;\n' > src/b.js
echo 'RATE = 2' > pkg/core.py; touch pkg/__init__.py
