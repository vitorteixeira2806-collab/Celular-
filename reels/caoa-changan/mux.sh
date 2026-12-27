cd "$(dirname "$0")"; o=$1; crf=$2; pre=$3
ffmpeg -v error -y -framerate 30 -start_number 0 -i frames/%05d.jpg -i audio/mix.wav -t 232 -vf "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p" -c:v libx264 -preset $pre -crf $crf -tune film -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv -c:a aac -b:a 256k -movflags +faststart -map 0:v -map 1:a $o
