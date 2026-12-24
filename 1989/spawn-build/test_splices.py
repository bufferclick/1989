import random,unittest
from splices import compose,retained_interval

def apply(b,ops):
    cursor=0;dst=bytearray()
    for at,n,v in sorted(ops):dst+=b[cursor:at]+v;cursor=at+n
    return bytes(dst+b[cursor:])

class Composition(unittest.TestCase):
    def test_two_writers(self):
        rng=random.Random(1989)
        def edits(n):
            rows=[];p=0
            while p<=n and rng.random()<.95:
                x=rng.randint(p,n);amount=rng.randint(0,min(7,n-x));v=rng.randbytes(rng.randrange(8));rows.append((x,amount,v));p=x+amount+1
            return rows
        for _ in range(1200):
            b=rng.randbytes(rng.randrange(80));a=edits(len(b));ab=apply(b,a);c=edits(len(ab));self.assertEqual(apply(b,compose(len(b),a,c)),apply(ab,c))
    def test_scoped_parameters(self):
        self.assertEqual(retained_interval(10,4,[(0,3,b'12'),(10,0,b'hello'),(14,9,b'')]),14)
        for edit in [(9,2,b''),(12,0,b'x')]:
            with self.assertRaises(ValueError):retained_interval(10,4,[edit])
        for b,c in [([(2,3,b'')],[]),([],[(3,0,b'')])]:
            with self.assertRaises(ValueError):compose(2,b,c)

if __name__=='__main__':unittest.main()
