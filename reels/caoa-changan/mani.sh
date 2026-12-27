cd "$(dirname "$0")"/web; python3 - <<'P'
import glob,json,os
c={n:len(glob.glob(f'clips/{n}/*.jpg')) for n in ('v02','v04','v08','v05','v06')}
p=sorted(os.path.basename(f)[:-6] for f in glob.glob('i/*_w.jpg'))
json.dump({'clips':c,'plates':p},open('a/plates.json','w'));print(c,p)
P
