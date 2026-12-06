import re,sys
log=open('main.log',errors='ignore').read().split('\n')
stack=[];out=[]
for i,l in enumerate(log):
    for m in re.finditer(r'\((\./[\w/\.\-]+\.tex)|\)',l):
        if m.group(0)==')':
            if stack: stack.pop()
        else: stack.append(m.group(1))
    if l.startswith('Overfull') or l.startswith('LaTeX Warning') or l.startswith('Package') and 'Warning' in l:
        out.append((stack[-1] if stack else '?', l[:110], log[i+1][:90] if i+1<len(log) else ''))
for o in out: print(o)
