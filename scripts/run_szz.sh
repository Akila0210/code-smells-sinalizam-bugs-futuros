#!/bin/bash
# Run szz.py on every project of the manifest, 2 in parallel, and delete each clone afterwards.
# Run as bash run_szz.sh <manifest.csv> <out_dir> <tmp_clone_dir>
M=$1; O=$2; S=$3; D=$(cd "$(dirname "$0")" && pwd); mkdir -p "$O" "$S"
one() {
  r=$1; n=${r//\//_}
  [ -f "$O/${n}_resumo.json" ] && return
  for t in 1 2 3; do rm -rf "$S/$n"; git clone -q --filter=blob:limit=1m --no-checkout "https://github.com/$r.git" "$S/$n" && break; sleep 20; done
  python3 "$D/szz.py" --repo "$r" --dir "$S/$n" --manifesto "$M" --saida "$O" >> "$O/log_$n.txt" 2>&1 || echo "FAILED $r" >> "$O/failures.txt"
  rm -rf "$S/$n"
}
export -f one; export S M O D
python3 -c "import csv,sys;print('\n'.join(r['repo'] for r in csv.DictReader(open(sys.argv[1],encoding='utf-8-sig'))))" "$M" | xargs -P 2 -I{} bash -c 'one {}'
