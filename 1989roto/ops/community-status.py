"""No credentials, writes, or private reads. Observe one documented public likes path."""
from http.client import HTTPSConnection, HTTPException

def status():
    conn=HTTPSConnection('modsfor1989-default-rtdb.europe-west1.firebasedatabase.app',timeout=10)
    try:
        conn.request('GET','/likes/fast-intro.json?orderBy=%22%24key%22&limitToFirst=1')
        code=conn.getresponse().status  # Never log the response body or identities.
        if code==200: return 'HTTP 200 on public likes. This is not a signed-in submission test or whole-policy verification.'
        if code in (401,403): return f'HTTP {code} on public likes: the community read is denied. The checked-in rules are not confirmed live.'
        return f'HTTP {code} on public likes: deployment status unknown.'
    except (OSError,HTTPException): return 'No response from the public likes path. Deployment status unknown.'
    finally: conn.close()

if __name__=='__main__': print(status())
