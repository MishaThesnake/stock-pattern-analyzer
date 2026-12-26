"""python pagetext.py <max chars> <url>...  prints readable text of public pages"""
import sys,re,html,subprocess
from concurrent.futures import ThreadPoolExecutor
def g(u):
    b=subprocess.run(['curl','-sL','-m','45',u],capture_output=True).stdout.decode('utf-8','ignore')
    if '<html' in b[:3000].lower(): b=re.sub(r'(?s)<(script|style|svg|nav|footer|head).*?</\1>',' ',b); b=re.sub(r'(?i)</(p|li|h\d|div|tr)>|<br[^>]*>','\n',b); b=html.unescape(re.sub(r'<[^>]+>','',b))
    return u,re.sub(r'\n\s*\n+','\n',re.sub(r'[ \t]+',' ',b))
n=int(sys.argv[1])
with ThreadPoolExecutor(6) as ex:
    for u,t in ex.map(g,sys.argv[2:]): print('\n=====',u,len(t)); print(t[:n])
