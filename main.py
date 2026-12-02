import os, re, sys, types, queue, threading, traceback
os.putenv('RADOV_CHILD', '1')
sys.modules.__setitem__('tkinter', types.ModuleType('tkinter'))
def log_crash(e):
    cp = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'crash_report.txt')
    open(cp, 'w', encoding='utf-8').write(e)
sys.excepthook = lambda t, v, tb: log_crash(''.join(traceback.format_exception(t, v, tb)))
from kivy.app import App
from kivy.clock import Clock
from kivy.core.audio import SoundLoader
from kivy.core.clipboard import Clipboard
from kivy.core.window import Window
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput
Window.softinput_mode = 'below_target'
Window.clearcolor = (0.06, 0.07, 0.09, 1)
from kivy.app import App
from kivy.clock import Clock
from kivy.core.audio import SoundLoader
from kivy.core.clipboard import Clipboard
from kivy.core.window import Window
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput
Window.softinput_mode = 'below_target'
Window.clearcolor = (0.06, 0.07, 0.09, 1)
from kivy.app import App
from kivy.clock import Clock
from kivy.core.audio import SoundLoader
from kivy.core.clipboard import Clipboard
from kivy.core.window import Window
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput
Window.softinput_mode = 'below_target'
Window.clearcolor = (0.06, 0.07, 0.09, 1)
ANSI_RE = re.compile(chr(27) + chr(91) + '[0-9;]*[A-Za-z]')
def esc_m(s): return s.replace('&', '&amp;').replace('[', '&bl;').replace(']', '&br;')
def colorize(line):
    e, l = esc_m(line), line.lower()
    if any(k in l for k in ['достижение', 'улика', 'сохранено', 'radv-']): return f'[color=#e8c168][b]{e}[/b][/color]'
    if any(k in l for k in ['ошибка', 'погиб', 'смерть', 'тревога', 'shield']): return f'[color=#e05a5a][b]{e}[/b][/color]'
    if any(k in l for k in ['успешно', 'расшифрован', 'взломан']): return f'[color=#5ec985]{e}[/color]'
    return e
class GuiStream:
    def __init__(self, app): self.app = app
    def write(self, text):
        if not text: return
        if chr(7) in text: self.app.play_beep(); text = text.replace(chr(7), '')
        clean = ANSI_RE.sub('', text).replace(chr(13), '')
        if clean: self.app.append_output(clean, replace_last=(chr(13) in text))
    def flush(self): pass

class DetectiveApp(App):
    def build(self):
        self.title, self.input_queue, self.max_chars, self.lines_buffer, self.sound_on = 'Детектив Про Радова', queue.Queue(), 32000, [], True
        d = os.path.dirname(os.path.abspath(__file__))
        self.beep_s, self.bg_s = SoundLoader.load(os.path.join(d, 'beep.wav')), SoundLoader.load(os.path.join(d, 'noir_bg.wav'))
        if self.bg_s: self.bg_s.loop, self.bg_s.volume = True, 0.35; self.bg_s.play()
        root = BoxLayout(orientation='vertical', padding='8dp', spacing='6dp')
        top = BoxLayout(size_hint_y=None, height='44dp', spacing='6dp')
        lbl = Label(text='[color=#e8c168][b]ДЕТЕКТИВ ПРО РАДОВА[/b][/color]', markup=True, halign='left', valign='middle')
        lbl.bind(size=lbl.setter('text_size')); top.add_widget(lbl)
        self.bsnd = Button(text='Звук: ВКЛ', size_hint_x=None, width='95dp', background_normal='', background_color=(0.18,0.22,0.28,1))
        self.bsnd.bind(on_release=self.toggle_sound); top.add_widget(self.bsnd)
        bres = Button(text='Заново', size_hint_x=None, width='85dp', background_normal='', background_color=(0.35,0.2,0.2,1))
        bres.bind(on_release=lambda *_: self.restart_game()); top.add_widget(bres); root.add_widget(top)
        self.scroll = ScrollView(do_scroll_x=False)
        self.out = Label(text='', markup=True, size_hint_y=None, halign='left', valign='top', font_size='15sp', line_height=1.22)
        self.out.bind(width=lambda i, v: setattr(i, 'text_size', (v-12, None)), texture_size=lambda i, v: setattr(i, 'height', v[1]+20))
        self.scroll.add_widget(self.out); root.add_widget(self.scroll)
        bot = BoxLayout(size_hint_y=None, height='46dp', spacing='6dp')
        self.inp = TextInput(hint_text='Введите команду...', multiline=False, background_color=(0.12,0.14,0.18,1), foreground_color=(1,1,1,1))
        self.inp.bind(on_text_validate=self.on_send); bot.add_widget(self.inp)
        bpst = Button(text='Вставить', size_hint_x=None, width='82dp', background_normal='', background_color=(0.18,0.22,0.28,1))
        bpst.bind(on_release=self.paste_clip); bot.add_widget(bpst)
        bsnd_btn = Button(text='Ввод', size_hint_x=None, width='75dp', background_normal='', background_color=(0.75,0.58,0.24,1), color=(0,0,0,1))
        bsnd_btn.bind(on_release=self.on_send); bot.add_widget(bsnd_btn); root.add_widget(bot)
        sys.stdout = sys.stderr = GuiStream(self); sys.modules['builtins'].input = self.gui_input
        threading.Thread(target=self.game_loop, daemon=True).start(); return root
    def toggle_sound(self, *_):
        self.sound_on = not self.sound_on; self.bsnd.text = 'Звук: ВКЛ' if self.sound_on else 'Звук: ВЫКЛ'
        if self.bg_s: (self.bg_s.play() if self.sound_on else self.bg_s.stop())
    def play_beep(self):
        if self.sound_on and self.beep_s: Clock.schedule_once(lambda *_: self.beep_s.play(), 0)
    def paste_clip(self, *_):
        try: self.inp.text += (Clipboard.paste() or '').strip()
        except Exception: pass
    def on_send(self, *_):
        c = self.inp.text.strip(); self.inp.text = ''
        self.append_output(chr(10) + '[color=#7aa2f7]> ' + esc_m(c) + '[/color]' + chr(10), raw=True)
        self.input_queue.put(c); Clock.schedule_once(lambda *_: setattr(self.inp, 'focus', True), 0.05)
    def restart_game(self):
        self.lines_buffer.clear(); self.out.text = ''; self.input_queue.put('__RESTART__')
    def gui_input(self, prompt=''):
        if prompt: self.append_output(prompt)
        v = self.input_queue.get()
        if v == '__RESTART__': raise SystemExit('RESTART')
        return v
    def append_output(self, text, replace_last=False, raw=False):
        def _u(_dt):
            fmt = text if raw else ''.join(colorize(x) for x in text.splitlines(keepends=True))
            if replace_last and self.lines_buffer: self.lines_buffer[-1] = fmt
            else: self.lines_buffer.append(fmt)
            ft = ''.join(self.lines_buffer)[-self.max_chars:]
            self.lines_buffer = [ft]; self.out.text = ft; self.scroll.scroll_y = 0
        Clock.schedule_once(_u, 0)
    def game_loop(self):
        while True:
            try:
                import radov_game; radov_game.DetectiveGame().play()
                self.append_output(chr(10) + '--- Игра завершена. Нажмите Заново. ---' + chr(10))
            except SystemExit as e:
                if str(e) != 'RESTART': self.append_output(chr(10) + '--- Сессия завершена. ---' + chr(10))
                else: continue
            except BaseException:
                err = traceback.format_exc(); log_crash(err)
                self.append_output(chr(10) + '[CRASH SHIELD]:' + chr(10) + err + chr(10))
            while self.input_queue.get() != '__RESTART__': pass
if __name__ == '__main__':
    try: DetectiveApp().run()
    except BaseException: log_crash(traceback.format_exc()); raise
