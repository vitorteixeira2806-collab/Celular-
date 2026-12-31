# prova.sh dir t1 t2 ... : quadros em 3 processos + folha de contato
cd /tmp/claude-0/s/180113839707/scratchpad/gac/h; d=$1; shift; rm -rf $d; T=("$@"); n=${#T[@]}; k=$(( (n+2)/3 )); for w in 0 1 2; do node shot.cjs $d "${T[@]:$((w*k)):$k}" & done; wait; m=$(ls $d/*.jpg | wc -l); echo "$m/$n"
cd $d; ffmpeg -v error -y -pattern_type glob -i '*.jpg' -vf "scale=640:-1,tile=3x$(( (m+2)/3 ))" -frames:v 1 ../$d.png
