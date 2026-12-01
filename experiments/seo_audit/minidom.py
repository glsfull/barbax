"""Tiny tolerant DOM builder on top of html.parser (stdlib only)."""
from html.parser import HTMLParser

VOID = {'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link', 'meta', 'param', 'source', 'track', 'wbr'}
RAW = {'script', 'style'}

class Node:
    __slots__ = ('tag', 'attrs', 'children', 'parent')
    def __init__(self, tag, attrs, parent):
        self.tag, self.attrs, self.children, self.parent = tag, dict(attrs), [], parent
    def cls(self):
        return (self.attrs.get('class') or '').split()
    def iter(self):
        st = [self]
        while st:
            n = st.pop()
            yield n
            st.extend(c for c in reversed(n.children) if isinstance(c, Node))
    def find_all(self, tag=None, cls=None, id=None, pred=None):
        out = []
        for n in self.iter():
            if n is self: continue
            if tag and n.tag != tag: continue
            if cls and cls not in n.cls(): continue
            if id and n.attrs.get('id') != id: continue
            if pred and not pred(n): continue
            out.append(n)
        return out
    def find(self, *a, **k):
        r = self.find_all(*a, **k)
        return r[0] if r else None
    def text(self, sep=' '):
        parts = []
        def rec(n):
            for c in n.children:
                if isinstance(c, str): parts.append(c)
                elif c.tag not in RAW:
                    if c.tag in ('br', 'p', 'div', 'li', 'h1', 'h2', 'h3', 'h4', 'tr', 'td', 'th'): parts.append(sep)
                    rec(c)
        rec(self)
        return ' '.join(''.join(parts).split())
    def raw_text(self):
        return ''.join(c for c in self.children if isinstance(c, str))

class Builder(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = Node('#root', {}, None); self.cur = self.root
    def handle_starttag(self, tag, attrs):
        n = Node(tag, [(k, v or '') for k, v in attrs], self.cur)
        self.cur.children.append(n)
        if tag not in VOID: self.cur = n
    def handle_startendtag(self, tag, attrs):
        self.cur.children.append(Node(tag, [(k, v or '') for k, v in attrs], self.cur))
    def handle_endtag(self, tag):
        n = self.cur
        while n is not None and n.tag != tag: n = n.parent
        if n is not None and n.parent is not None: self.cur = n.parent
    def handle_data(self, d):
        self.cur.children.append(d)

def parse(html):
    b = Builder()
    b.feed(html); b.close()
    return b.root
