"""Puts the whole shrine in one file that opens with a double-click, no server needed: python build.py  ->  black-templars.html"""
import base64, json, pathlib, re

R = pathlib.Path(__file__).parent; read = lambda n: (R / n).read_text(encoding='utf8')
uri = lambda p: f'data:image/{p.suffix[1:]};base64,' + base64.b64encode(p.read_bytes()).decode()
names = sorted(p.stem for p in (R / 'img').glob('*.webp') if p.stem != 'still')
h = read('index.html')
h = h.replace('img/icon.png', uri(R / 'img/icon.png')).replace('img/still.webp', uri(R / 'img/still.webp'))
h = h.replace('<script src="layout.js"></script>', '<script>' + read('layout.js') + 'window.SHRINE_IMAGES = ' + json.dumps({n: uri(R / f'img/{n}.webp') for n in names}) + ';</script>').replace('<script src="shrine.js"></script>', '<script>\n' + read('shrine.js') + '</script>')
assert not re.search(r'(src|href)="(?!data:)', h)
(R / 'black-templars.html').write_text(h, encoding='utf8'); print('black-templars.html', round(len(h) / 1e6, 1), 'MB')
