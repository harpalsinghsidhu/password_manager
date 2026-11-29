# VAULT - tiny offline password manager (Kivy, touch-only).
# Crypto is stdlib only: PBKDF2 key -> HMAC-SHA256 counter-mode stream -> HMAC tag (encrypt-then-MAC).
import os, json, hmac, hashlib, secrets, string
from kivy.app import App
from kivy.clock import Clock
from kivy.core.clipboard import Clipboard
from kivy.core.window import Window
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput


def xor(a, b): return bytes(x ^ y for x, y in zip(a, b))


def keys(pw, salt):
    k = hashlib.pbkdf2_hmac('sha256', pw.encode(), salt, 200000, 64)
    return k[:32], k[32:]


def pad(k, nonce, n):
    return b''.join(hmac.new(k, nonce + i.to_bytes(4, 'big'), 'sha256').digest() for i in range(n // 32 + 1))[:n]


def seal(pw, data):
    salt, nonce = os.urandom(16), os.urandom(16)
    ke, km = keys(pw, salt)
    body = salt + nonce + xor(data, pad(ke, nonce, len(data)))
    return body + hmac.new(km, body, 'sha256').digest()


def unseal(pw, blob):
    ke, km = keys(pw, blob[:16])
    if not hmac.compare_digest(blob[-32:], hmac.new(km, blob[:-32], 'sha256').digest()): return None
    return xor(blob[32:-32], pad(ke, blob[16:32], len(blob) - 64))


def btn(text, f, **kw):
    b = Button(text=text, **kw)
    b.bind(on_release=f)
    return b


def field(hint, **kw):
    return TextInput(hint_text=hint, multiline=False, size_hint_y=None, height='48dp', font_size='18sp', **kw)


class Vault(App):
    def build(self):
        Window.softinput_mode = 'below_target'
        self.path = os.path.join(self.user_data_dir, 'vault.bin')
        self.box = BoxLayout(orientation='vertical', padding=12, spacing=10)
        self.lock()
        return self.box

    def on_pause(self):
        self.lock()
        return True

    def show(self, *ws):
        self.box.clear_widgets()
        for w in ws: self.box.add_widget(w)

    def pop(self, title, *ws):
        box = BoxLayout(orientation='vertical', padding=10, spacing=8)
        for w in ws: box.add_widget(w)
        self.p = Popup(title=title, content=box, size_hint=(.92, .8))
        self.p.open()

    def save(self):
        with open(self.path + '.tmp', 'wb') as f: f.write(seal(self.pw, json.dumps(self.items).encode()))
        os.replace(self.path + '.tmp', self.path)

    def lock(self):
        if getattr(self, 'p', None): self.p.dismiss()
        self.pw, self.items, new = None, [], not os.path.exists(self.path)
        self.ti, self.t2 = field('Master password', password=True), field('Repeat password', password=True)
        self.note = Label(size_hint_y=None, height='40dp')
        self.show(Label(text='Create a master password' if new else 'Vault locked', font_size='24sp'),
                  self.ti, *([self.t2] if new else []), self.note,
                  btn('Create' if new else 'Unlock', self.unlock, size_hint_y=None, height='56dp'))

    def unlock(self, *a):
        pw, ex = self.ti.text, os.path.exists(self.path)
        if ex:
            data = unseal(pw, open(self.path, 'rb').read())
            if data is None: self.note.text = 'Wrong password'; return
            self.items = json.loads(data)
        elif len(pw) < 8 or pw != self.t2.text:
            self.note.text = 'Min 8 characters, both must match'; return
        self.pw = pw
        if not ex: self.save()
        self.home()

    def home(self):
        grid = GridLayout(cols=1, spacing=8, size_hint_y=None)
        grid.bind(minimum_height=grid.setter('height'))
        for i, (s, u, p) in enumerate(self.items):
            grid.add_widget(btn('%s\n%s' % (s, u), lambda b, i=i: self.view(i), size_hint_y=None, height='64dp'))
        sv = ScrollView()
        sv.add_widget(grid)
        row = BoxLayout(size_hint_y=None, height='56dp', spacing=10)
        row.add_widget(btn('+ Add', self.add))
        row.add_widget(btn('Lock', lambda *a: self.lock()))
        self.show(sv, row)

    def view(self, i):
        s, u, p = self.items[i]
        lbl = Label(text='%s\n%s\n%s' % (s, u, '*' * len(p)), font_size='18sp')

        def copy(*a):
            Clipboard.copy(p)
            Clock.schedule_once(lambda dt: Clipboard.copy(''), 30)

        def delete(b):
            if b.text == 'Delete': b.text = 'Tap again to delete'; return
            del self.items[i]
            self.save(); self.p.dismiss(); self.home()
        self.pop(s, lbl, btn('Copy password (clears in 30s)', copy),
                 btn('Show', lambda *a: setattr(lbl, 'text', '%s\n%s\n%s' % (s, u, p))), btn('Delete', delete))

    def add(self, *a):
        f = [field(h) for h in ('Site', 'Username', 'Password')]

        def gen(*a): f[2].text = ''.join(secrets.choice(string.ascii_letters + string.digits + '!@#$%&*') for _ in range(16))

        def ok(*a):
            if not (f[0].text and f[2].text): return
            self.items.append([x.text for x in f])
            self.items.sort(key=lambda x: x[0].lower())
            self.save(); self.p.dismiss(); self.home()
        self.pop('New entry', *f, btn('Generate password', gen), btn('Save', ok))


if __name__ == '__main__':
    Vault().run()
