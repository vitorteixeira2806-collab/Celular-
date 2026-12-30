cd /tmp/claude-0/s/180113839707/scratchpad/gac/audio
J=$(ffmpeg -hide_banner -i pre2.wav -af loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json -f null - 2>&1 | sed -n '/^{/,/^}/p'); echo "$J" | grep -E 'input_(i|tp|lra)'
g(){ echo "$J" | python3 -c "import json,sys;print(json.load(sys.stdin)['$1'])"; }
V=$(python3 -c "print(round(-14-($(g input_i))+.35,2))"); echo ganho $V
ffmpeg -v error -y -i pre2.wav -af "aresample=192000,volume=${V}dB,alimiter=limit=0.84:attack=3:release=120:level=disabled,aresample=48000" mix2.wav
ffmpeg -hide_banner -i mix2.wav -af ebur128=peak=true -f null - 2>&1 | grep -E '^ +(I|LRA|Peak):' | tail -3
