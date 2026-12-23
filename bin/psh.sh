echo "DIFF::sh_flags=$-"
x=$(cd src && pwd); echo "DIFF::sh_cd=$(echo "$x" | wc -l)"
echo "DIFF::sh_echo=$(echo 'a\tb' | cat -v)"
echo "DIFF::sh_ifs=$(set -- $(echo a:b c); echo $#)"
