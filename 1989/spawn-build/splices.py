"""Compose checked, monotonically ordered file edits without embedding the source file.
Used by the authoring tool only. A mod can never submit a byte range or an edit.
"""
def _walk(n, moves):
    cursor=0
    for at,remove,insert in sorted(moves):
        if not 0<=cursor<=at<=at+remove<=n:raise ValueError('Overlapping or out-of-range scene edits')
        if cursor!=at:yield cursor,at,b''
        if insert:yield at,at,insert
        cursor=at+remove
    if cursor<n:yield cursor,n,b''


def compose(length,first,second):
    """Keep a span's input coordinates (or its literal bytes) across both edit passes."""
    parts=list(_walk(length,first)); size=sum(b-a+len(v) for a,b,v in parts)
    # Second references the *intermediate* bank. Original spans stay original,
    # even when a metadata update splits one of the first writer's new literals.
    end=0; spans=[]
    for a,b,v in parts:
        n=b-a+len(v);spans.append((end,end+n,a,v));end+=n
    i=0;cursor=0;pending=bytearray();result=[]
    for low,high,literal in _walk(size,second):
        if literal:pending+=literal;continue
        while i<len(spans) and spans[i][1]<=low:i+=1
        j=i
        while j<len(spans) and spans[j][0]<high:
            l,r,a,v=spans[j];lo=max(low,l)-l;hi=min(high,r)-l
            if v:pending+=v[lo:hi]
            else:
                at=a+lo
                if cursor>at:raise ValueError('Composition rearranged source bytes')
                if at!=cursor or pending:result.append((cursor,at-cursor,bytes(pending)));pending.clear()
                cursor=a+hi
            j+=1
    if cursor!=length or pending:result.append((cursor,length-cursor,bytes(pending)))
    return result


def retained_interval(start,size,edits):
    """Location of an unchanged nonempty interval after a writer's splices."""
    if size<=0:raise ValueError('Empty parameter')
    shift=0
    for at,remove,insert in sorted(edits):
        if at+remove<=start:shift+=len(insert)-remove
        elif at<start+size:raise ValueError('A second writer changed a variable field')
    return start+shift
