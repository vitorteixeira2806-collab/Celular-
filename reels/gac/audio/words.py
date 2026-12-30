import sys,json,librosa,warnings;warnings.filterwarnings('ignore')
from faster_whisper import WhisperModel
f,a,b,o=sys.argv[1],float(sys.argv[2]),float(sys.argv[3]),sys.argv[4]
y,_=librosa.load(f,sr=16000,offset=a,duration=b-a);m=WhisperModel('small',device='cpu',compute_type='int8',cpu_threads=2)
s,_=m.transcribe(y,language='pt',word_timestamps=True,beam_size=3);json.dump([[w.word.strip(),round(w.start+a,3),round(w.end+a,3)] for q in s for w in q.words],open(o,'w'),ensure_ascii=False)
