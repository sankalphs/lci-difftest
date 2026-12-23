#!/bin/bash
mkdir -p "$2"; for ((i=2;i<60;i++)); do p=1; for ((j=2;j*j<=i;j++)); do ((i%j)) || p=0; done; ((p)) && echo $i; done > "$2/p.txt"
