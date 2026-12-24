check() { [[ $1 =~ ^[a-z]{5}$ ]] || { echo "bad name $1"; exit 4; }; }
