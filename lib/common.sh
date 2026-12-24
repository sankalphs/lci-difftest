check() { [[ $1 =~ ^[a-z]+$ ]] || { echo "bad name $1"; exit 4; }; }
