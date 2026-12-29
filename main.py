import os, re, sys, types, queue, importlib, threading, traceback

os.putenv('RADOV_CHILD', '1')
sys.modules.__setitem__('tkinter', types.ModuleType('tkinter'))

def log_crash(err_text):
    try:
        cp = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'crash_report.txt')
        with open(cp, 'w', encoding='utf-8') as f:
            f.write(err_text)
    except Exception:
        pass

sys.excepthook = lambda t, v, tb: log_crash(''.join(traceback.format_exception(t, v, tb)))

from kivy.app import App
from kivy.lang import Builder as _EmojiBuilder
import os as _os_font
if _os_font.path.exists(_os_font.path.join(_os_font.path.dirname(_os_font.path.abspath(__file__)), "game_font.ttf")):
    _EmojiBuilder.load_string('<Label>:\n    font_name: "game_font.ttf"\n<Button>:\n    font_name: "game_font.ttf"\n<TextInput>:\n    font_name: "game_font.ttf"')

from kivy.clock import Clock
from kivy.core.audio import SoundLoader
from kivy.core.clipboard import Clipboard
from kivy.core.window import Window
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput

try:
    from jnius import autoclass
    _AndroidMP = autoclass('android.media.MediaPlayer')
except Exception:
    _AndroidMP = None

Window.softinput_mode = 'below_target'
Window.clearcolor = (0.06, 0.07, 0.09, 1)
ANSI_RE = re.compile(r'\x1b\[[0-9;]*[A-Za-z]')

def esc_m(s):
    return s.replace('&', '&amp;').replace('[', '&bl;').replace(']', '&br;')

def colorize(line):
    e, l = esc_m(line), line.lower()
    if any(k in l for k in ['достижение', 'улика', 'сохранено', 'radv-']):
        return f'[color=#e8c168][b]{e}[/b][/color]'
    if any(k in l for k in ['ошибка', 'погиб', 'смерть', 'тревога', 'shield', 'крах']):
        return f'[color=#e05a5a][b]{e}[/b][/color]'
    if any(k in l for k in ['успешно', 'расшифрован', 'взломан', 'разрешён']):
        return f'[color=#5ec985]{e}[/color]'
    return e

class GuiStream:
    def __init__(self, app):
        self.app = app
    def write(self, text):
        if not text: return
        if '\a' in text:
            self.app.play_beep()
            text = text.replace('\a', '')
        has_cr = '\r' in text
        clean = ANSI_RE.sub('', text).replace('\r', '')
        if clean:
            self.app.append_output(clean, replace_last=has_cr)
    def flush(self): pass

class DetectiveApp(App):
    def build(self):
        self.title = 'Детектив Про Радова'
        self.input_queue = queue.Queue()
        self.max_chars = 6500
        self.lines_buffer = []
        self.sound_on = True
        self._pending_chunks = []
        self._flush_scheduled = False

        self.base_dir = os.path.dirname(os.path.abspath(__file__))
        self.music_dir = os.path.join(self.base_dir, 'music')
        beep_path = os.path.join(self.base_dir, 'beep.wav')
        self.beep_s = SoundLoader.load(beep_path) if os.path.exists(beep_path) else None
        self.playlist = sorted([os.path.join(self.music_dir, fn) for fn in os.listdir(self.music_dir) if fn.startswith('bg_') and fn.endswith('.mp3')]) if os.path.exists(self.music_dir) else []
        if not self.playlist and os.path.exists(os.path.join(self.base_dir, 'noir_bg.wav')):
            self.playlist = [os.path.join(self.base_dir, 'noir_bg.wav')]
        self.track_idx, self.special_mode, self.bg_s, self.mp = 0, False, None, None
        self._music_gen, self._music_loading, self._first_run = 0, False, True

        root = BoxLayout(orientation='vertical', padding='8dp', spacing='6dp')
        top = BoxLayout(size_hint_y=None, height='42dp', spacing='4dp')
        lbl = Label(text='[color=#e8c168][b]ДЕТЕКТИВ ПРО РАДОВА[/b][/color]', font_size='13sp', markup=True, halign='left', valign='middle')
        lbl.bind(size=lbl.setter('text_size'))
        top.add_widget(lbl)

        self.btrk = Button(text='Трек >>', font_size='12sp', size_hint_x=None, width='62dp', background_normal='', background_color=(0.18,0.22,0.28,1))
        self.btrk.bind(on_release=self.next_track)
        top.add_widget(self.btrk)
        self.bsnd = Button(text='Звук: ВКЛ', font_size='12sp', size_hint_x=None, width='82dp', background_normal='', background_color=(0.18,0.22,0.28,1))
        self.bsnd.bind(on_release=self.toggle_sound)
        top.add_widget(self.bsnd)

        bres = Button(text='Заново', font_size='12sp', size_hint_x=None, width='68dp', background_normal='', background_color=(0.35,0.2,0.2,1))
        bres.bind(on_release=lambda *_: self.restart_game())
        top.add_widget(bres)
        root.add_widget(top)

        self.scroll = ScrollView(do_scroll_x=False)
        self.out = Label(text='', markup=True, size_hint_y=None, halign='left', valign='top', font_size='15sp', line_height=1.22)
        self.out.bind(width=lambda i, v: setattr(i, 'text_size', (v-12, None)), texture_size=lambda i, v: setattr(i, 'height', v[1]+20))
        self.scroll.add_widget(self.out)
        root.add_widget(self.scroll)

        bot = BoxLayout(size_hint_y=None, height='46dp', spacing='6dp')
        self.inp = TextInput(hint_text='Введите команду...', multiline=False, background_color=(0.12,0.14,0.18,1), foreground_color=(1,1,1,1))
        self.inp.bind(on_text_validate=self.on_send)
        bot.add_widget(self.inp)

        bpst = Button(text='Вставить', size_hint_x=None, width='82dp', background_normal='', background_color=(0.18,0.22,0.28,1))
        bpst.bind(on_release=self.paste_clip)
        bot.add_widget(bpst)

        bsnd_btn = Button(text='Ввод', size_hint_x=None, width='75dp', background_normal='', background_color=(0.75,0.58,0.24,1), color=(0,0,0,1))
        bsnd_btn.bind(on_release=self.on_send)
        bot.add_widget(bsnd_btn)
        root.add_widget(bot)

        sys.stdout = sys.stderr = GuiStream(self)
        sys.modules['builtins'].input = self.gui_input
        Clock.schedule_once(lambda *_: self._play_current_bg(), 0.4)
        Clock.schedule_interval(self._check_music_loop, 2.0)
        Clock.schedule_once(lambda *_: threading.Thread(target=self.game_loop, daemon=True).start(), 0.7)
        return root

    def _stop_bg(self):
        if self.mp:
            try:
                if self.mp.isPlaying(): self.mp.stop()
                self.mp.release()
            except Exception: pass
            self.mp = None
        if self.bg_s:
            try: self.bg_s.stop(); self.bg_s.unload()
            except Exception: pass
            self.bg_s = None

    def _is_playing(self):
        if self.mp:
            try: return bool(self.mp.isPlaying())
            except Exception: return False
        return bool(self.bg_s and self.bg_s.state == 'play')

    def _load_async(self, fp, loop, vol):
        self._stop_bg()
        if not os.path.exists(fp): return
        if _AndroidMP is not None:
            try:
                mp = _AndroidMP()
                mp.setDataSource(fp)
                mp.setLooping(bool(loop))
                mp.setVolume(float(vol), float(vol))
                mp.prepare()
                if self.sound_on: mp.start()
                self.mp = mp
                return
            except Exception:
                self.mp = None
        self._music_gen += 1
        gen = self._music_gen
        self._music_loading = True
        def _w():
            snd = SoundLoader.load(fp)
            def _a(_dt):
                if gen != self._music_gen:
                    if snd: snd.unload()
                    return
                self._music_loading = False
                self.bg_s = snd
                if self.bg_s:
                    self.bg_s.loop, self.bg_s.volume = loop, vol
                    if self.sound_on: self.bg_s.play()
            Clock.schedule_once(_a, 0)
        threading.Thread(target=_w, daemon=True).start()

    def _play_current_bg(self):
        if not self.playlist: self._stop_bg(); return
        self._load_async(self.playlist[self.track_idx % len(self.playlist)], False, 0.35)

    def _check_music_loop(self, _dt):
        if self._music_loading: return
        if self.sound_on and not self.special_mode and self.playlist:
            if not self._is_playing():
                self.track_idx = (self.track_idx + 1) % len(self.playlist)
                self._play_current_bg()

    def next_track(self, *_):
        self.special_mode = False
        if self.playlist:
            self.track_idx = (self.track_idx + 1) % len(self.playlist)
            self._play_current_bg()

    def play_special_music(self, track_name):
        def _sw(_dt):
            self.special_mode = True
            p = os.path.join(self.music_dir, f'{track_name}.mp3')
            if os.path.exists(p): self._load_async(p, True, 0.45)
        Clock.schedule_once(_sw, 0)

    def toggle_sound(self, *_):
        self.sound_on = not self.sound_on
        self.bsnd.text = 'Звук: ВКЛ' if self.sound_on else 'Звук: ВЫКЛ'
        if self.mp:
            try: self.mp.start() if self.sound_on else self.mp.pause()
            except Exception: pass
        elif self.bg_s:
            self.bg_s.play() if self.sound_on else self.bg_s.stop()

    def play_beep(self):
        if self.sound_on and self.beep_s:
            Clock.schedule_once(lambda *_: self.beep_s.play(), 0)

    def paste_clip(self, *_):
        try: self.inp.text += (Clipboard.paste() or '').strip()
        except Exception: pass

    def on_send(self, *_):
        c = self.inp.text.strip()
        self.inp.text = ''
        self.append_output('\n[color=#7aa2f7]> ' + esc_m(c) + '[/color]\n', raw=True)
        self.input_queue.put(c)
        Clock.schedule_once(lambda *_: setattr(self.inp, 'focus', True), 0.05)

    def restart_game(self):
        if self.special_mode:
            self.special_mode = False
            self._play_current_bg()
        self.lines_buffer.clear()
        self._pending_chunks.clear()
        self.out.text = ''
        self.input_queue.put('__RESTART__')

    def gui_input(self, prompt=''):
        if prompt: self.append_output(prompt)
        v = self.input_queue.get()
        if v == '__RESTART__': raise SystemExit('RESTART')
        return v

    def append_output(self, text, replace_last=False, raw=False):
        if not self.special_mode:
            if 'КОНЦОВКА 3:' in text or 'КОНЦОВКА 13:' in text:
                self.play_special_music('lujon')
            elif 'КОНЦОВКА 1:' in text or 'КОНЦОВКА 2:' in text:
                self.play_special_music('uvertjura')
        fmt = text if raw else ''.join(colorize(x) for x in text.splitlines(keepends=True))
        if 'RADV-' in text:
            m = re.search(r'(RADV-[A-Za-z0-9\-]+)', text)
            if m:
                code_to_copy = m.group(1)
                Clock.schedule_once(lambda *_: self._copy_clip(code_to_copy), 0)
        self._pending_chunks.append((fmt, replace_last))
        if not self._flush_scheduled:
            self._flush_scheduled = True
            Clock.schedule_once(self._flush_output, 0.03)

    def _copy_clip(self, s):
        try: Clipboard.copy(s)
        except Exception: pass

    def _flush_output(self, _dt):
        self._flush_scheduled = False
        if not self._pending_chunks: return
        chunks = self._pending_chunks[:]
        self._pending_chunks.clear()
        for fmt, replace_last in chunks:
            if replace_last and self.lines_buffer: self.lines_buffer[-1] = fmt
            else: self.lines_buffer.append(fmt)
        ft = ''.join(self.lines_buffer)[-self.max_chars:]
        self.lines_buffer = [ft]
        self.out.text = ft
        self.scroll.scroll_y = 0

    def game_loop(self):
        while True:
            try:
                import radov_game
                if not self._first_run: importlib.reload(radov_game)
                self._first_run = False
                game = radov_game.DetectiveGame()
                game.print_slow = lambda txt, delay=0.002: print(txt)
                game.play()
                self.append_output('\n--- Игра завершена. Нажмите Заново. ---\n')
            except SystemExit as e:
                if str(e) != 'RESTART': self.append_output('\n--- Сессия завершена. ---\n')
                else: continue
            except BaseException:
                err = traceback.format_exc()
                log_crash(err)
                self.append_output('\n[CRASH SHIELD]:\n' + err + '\n')
            while self.input_queue.get() != '__RESTART__': pass

if __name__ == '__main__':
    try: DetectiveApp().run()
    except BaseException: log_crash(traceback.format_exc()); raise
