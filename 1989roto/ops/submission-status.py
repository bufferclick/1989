"""One anonymous, non-mutating health check of the website's own Firebase callable.
No project selector, cookies, tokens, redirects, mod fields or database requests.
"""
import argparse
import http.client
import json

HOST = 'europe-west1-modsfor1989.cloudfunctions.net'
PATH = '/submitOverlayV2'
ORIGIN = 'https://1989.ro.to'


def classify(status, origin, code):
    if status == 401 and code == 'UNAUTHENTICATED' and origin in ('*', ORIGIN):
        return True, 'HTTP 401 UNAUTHENTICATED with site CORS: the callable answers. A signed-in schema check and a private receipt are still required.'
    if status == 404:
        return False, 'HTTP 404: no callable was found at the configured regional URL. The owner should check the Firebase deployment, not ask users to sign in again.'
    if status == 403:
        return False, 'HTTP 403: the endpoint refused the request. Check the deployment and function invocation policy in the Firebase project.'
    if status == 401:
        return False, 'HTTP 401 without the expected callable response or site CORS. Check the Firebase endpoint and origin policy.'
    return False, f'HTTP {status}: unexpected response. This does not confirm a browser-callable review service.'


def probe():
    conn = http.client.HTTPSConnection(HOST, timeout=12)
    try:
        # Even if the V2 function exists, it authenticates before returning its schema.
        conn.request('POST', PATH, b'{"data":{"operation":"describe"}}',
                     {'Content-Type': 'application/json', 'Origin': ORIGIN})
        res = conn.getresponse()
        body = res.read(8193)
        try:
            obj = json.loads(body) if len(body) <= 8192 else None
            error = obj.get('error') if isinstance(obj, dict) else None
            code = error.get('status') if isinstance(error, dict) else None
        except (ValueError, UnicodeError):
            code = None
        return classify(res.status, res.getheader('Access-Control-Allow-Origin'), code)
    except (OSError, http.client.HTTPException):
        return False, 'No HTTPS response from the configured endpoint; deployment status unknown.'
    finally:
        conn.close()


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--expect-auth-wall', action='store_true', help='Exit nonzero unless the anonymous callable responds as expected')
    args = p.parse_args()
    ok, note = probe()
    print('Submission endpoint:', note)
    raise SystemExit(0 if ok or not args.expect_auth_wall else 1)
