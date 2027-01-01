"""Portable converter with the shared Stereo-Tools controls and path selection."""
from . import ui_standard as ui
from . import ui_ctk as ui_widgets
import sys
from pathlib import Path
from dataclasses import replace
import json,queue,threading,time
import tkinter as tk
from tkinter import filedialog
from wigglinde import app_dialogs as messagebox
import customtkinter as ctk
from . import __version__,theme as T
from .titlebar import install_tk_titlebars
from .devices import graphics_adapters
from .models import DEFAULT_MODEL,MODELS
from .diagnostics import error_message, expire_logs
from .batch_worker import BatchProcess
from .i18n import tr,message,TEXT
from .export_options import WIGGLE_HEIGHTS, WiggleOptions
from .processor import collect_files,EXTENSIONS

def app_directory():
    if getattr(sys,'frozen',False):
        executable=Path(sys.executable).resolve()
        # Keep portable settings/models beside the .app, outside its signed contents.
        if sys.platform=='darwin' and executable.parent.name=='MacOS' and executable.parents[2].suffix=='.app':
            return executable.parents[3]
        return executable.parent
    return Path(__file__).resolve().parents[2]

def screen_work_area(window):
    if sys.platform=='win32':
        import ctypes
        from ctypes.wintypes import RECT
        area=RECT()
        if ctypes.windll.user32.SystemParametersInfoW(0x0030,0,ctypes.byref(area),0):
            return area.left,area.top,area.right,area.bottom
    return 0,0,window.winfo_screenwidth(),window.winfo_screenheight()


def _bind_entry_focus(root):
    # CTk draws its own border around the native Entry. Restore the exact
    # per-field style on exit, including the original corner geometry.
    def enter(event):
        field = event.widget.master
        if not isinstance(field, (ctk.CTkEntry, ctk.CTkComboBox)):
            return
        if field.cget('state') == 'disabled' or hasattr(field, '_focus_edge'):
            return
        ui_widgets.reveal(field)
        field._focus_edge = (field.cget('border_color'), field.cget('border_width'))
        # CTkEntry recalculates the native text area's vertical padding
        # from the border width. Only the painted focus edge should change.
        entry = event.widget
        padding = entry.grid_info()['pady'] if isinstance(field, ctk.CTkEntry) else None
        field.configure(border_color='#c6a95e', border_width=1)
        if padding is not None:
            entry.grid_configure(pady=padding)

    def leave(event):
        field = event.widget.master
        if hasattr(field, '_focus_edge'):
            color, width = field._focus_edge
            del field._focus_edge
            field.configure(border_color=color, border_width=width)

    root.bind_class('Entry', '<FocusIn>', enter, add='+')
    root.bind_class('Entry', '<FocusOut>', leave, add='+')


class WigglindeApp(ctk.CTk):
    def __init__(self,app_dir=None):
        ctk.set_appearance_mode('dark');super().__init__()
        ui.install(self, ctk_theme=ctk.ThemeManager.theme)
        _bind_entry_focus(self)
        self.withdraw()
        if sys.platform.startswith("linux"):
            self.update_idletasks()
        self.attributes("-alpha", 0.0)
        install_tk_titlebars(self)
        self.app_dir=Path(app_dir or app_directory());self.settings_path=self.app_dir/'settings.json'
        expire_logs(self.app_dir / 'logs')
        icon=self.app_dir/'assets/wigglinde.ico'
        if sys.platform=='win32' and icon.is_file():
            self._window_icon_path = str(icon)
            self.iconbitmap(default=str(icon))
            self.iconbitmap(str(icon))
        elif icon.is_file():
            from PIL import Image,ImageTk
            with Image.open(icon) as image:self._window_icon=ImageTk.PhotoImage(image.convert('RGBA'),master=self)
            self.iconphoto(True,self._window_icon)
        try:self.settings=json.loads(self.settings_path.read_text(encoding='utf-8'))
        except (OSError,ValueError):self.settings={}
        self.locale=self.settings.get('language','de');self.locale='en' if self.locale=='en' else 'de'
        left,top,right,bottom=screen_work_area(self);scale=self._get_window_scaling()
        width=min(820,max(780,int((right-left-32)/scale)))
        height=min(650,max(600,int((bottom-top-72)/scale)))
        self.minsize(780,600);self.geometry(f'{width}x{height}')
        self.configure(fg_color=T.BG_MAIN);self.grid_columnconfigure(0,weight=1);self.grid_rowconfigure(4,weight=1)
        self.files=[];self.source_root=None;self.controls=[];self.running=False;self.processor=None
        self.events=queue.Queue();self.cancel_event=threading.Event();self.started=0
        self.settings.pop('layout',None)
        self.standard=ctk.BooleanVar(value=self.settings.get('standard_output',True));self.own=ctk.StringVar(value=self.settings.get('own_output',''))
        self.input_file=ctk.StringVar(value=self.settings.get('last_input_file',''))
        self.input_folder=ctk.StringVar(value='' if self.input_file.get() else self.settings.get('last_input_folder',''));self.changing_input=False
        saved_options=WiggleOptions.from_settings(self.settings.get('wiggle',{}))
        self.wiggle_options=saved_options
        self.cycles=ctk.StringVar(value=str(saved_options.video_cycles))
        self.kind=ctk.StringVar(value=self.tr('png') if saved_options.format=='png' else saved_options.format.upper())
        saved_size={'mp4':saved_options.video_height,'gif':saved_options.gif_long_side,'png':saved_options.png_height,'avif':saved_options.avif_height}[saved_options.format]
        self.size=ctk.StringVar(value=str(saved_size));self.fps=ctk.StringVar(value=str(saved_options.fps));self.duration=ctk.StringVar(value=f'{saved_options.cycle_seconds:g}')
        self.save_depth=ctk.BooleanVar(value=self.settings.get('save_depth',False) is True)
        saved_model=self.settings.get('model',DEFAULT_MODEL)
        self.model_name=ctk.StringVar(value=saved_model if saved_model in MODELS else DEFAULT_MODEL)
        self.settings.pop('iterations',None);self.settings.pop('renderer',None)
        self.language=ctk.StringVar(value='English' if self.locale=='en' else 'Deutsch')
        self.adapters={'CPU':None,**{f'GPU {i}: {name}':i for i,name in graphics_adapters()}}
        saved=self.settings.get('device_id')
        if saved is not None and saved not in self.adapters.values():self.adapters[f'GPU {saved} ({self.tr("unavailable")})']=saved
        label=next(label for label,ident in self.adapters.items() if ident==saved)
        self.device=ctk.StringVar(value=label);self.status_value=('ready',{});self.last_file='';self.elapsed_seconds=None;self.error_count=0
        self.localized=[];self._build();self._dependencies()
        self.input_file.trace_add('write',lambda *_:self._input_changed(self.input_file,self.input_folder))
        self.input_folder.trace_add('write',lambda *_:self._input_changed(self.input_folder,self.input_file))
        self.own.trace_add('write',lambda *_:self._dependencies())
        self.protocol('WM_DELETE_WINDOW',self._close);self.after(100,self._poll)

        self.update_idletasks()
        if sys.platform == "win32":
            from .window_fit import track_normal_window
            track_normal_window(self)
        self.deiconify()
        self.update()
        if sys.platform.startswith("linux"):
            if not self.winfo_viewable():
                self.wait_visibility()
            painted = tk.BooleanVar(master=self)
            self.after_idle(lambda: self.after(32, painted.set, True))
            self.wait_variable(painted)
            self.update_idletasks()
        if self.tk.call("info", "commands", str(self)):
            self.update_idletasks()
            ui.fit_initial_position(self)
            self.attributes("-alpha", 1.0)

    def tr(self,key,**values):return tr(self.locale,key,**values)
    def _set_scaling(self, new_widget_scaling, new_window_scaling):
        previous = self._get_window_scaling()
        super()._set_scaling(new_widget_scaling, new_window_scaling)
        if sys.platform == 'win32' and previous != new_window_scaling:
            from .window_fit import schedule_fit
            schedule_fit(self, new_window_scaling, (780, 600))

    def _localize(self,widget,key):
        if key in TEXT:self.localized.append((widget,key))
        return widget
    def _label(self,parent,text,**kw):
        return self._localize(ctk.CTkLabel(parent,text=self.tr(text) if text in TEXT else text,text_color=T.TEXT,font=(T.FONT_FAMILY,13),**kw),text)
    def _button(self,parent,text,command,**kw):
        b=ui_widgets.CTkButton(parent,text=self.tr(text) if text in TEXT else text,command=command,height=30 if kw.get("role") else 28,**kw);b.grid_propagate(False);self.controls.append(b);return self._localize(b,text)
    def _menu(self,parent,variable,values,command=None,width=140,*,lines=1):
        b=ui_widgets.CTkOptionMenu(parent,variable=variable,values=values,command=command,width=width,height=28 if lines==1 else 46,lines=lines,dynamic_resizing=False,fg_color=T.PANEL,button_color=T.PANEL_HOVER,button_hover_color=T.BORDER,dropdown_fg_color=T.BG_SOFT,dropdown_hover_color=T.PANEL_HOVER,text_color=T.TEXT,text_color_disabled=T.TEXT_DISABLED,dropdown_text_color=T.TEXT);self.controls.append(b);return b
    def _check(self,parent,text,var,command=None):
        b=ui_widgets.CTkCheckBox(parent,text=self.tr(text) if text in TEXT else text,variable=var,command=command,fg_color=T.GOLD,hover_color=T.GOLD_LIGHT,border_color=T.BORDER,text_color=T.TEXT,text_color_disabled=T.TEXT_DISABLED,height=24);self.controls.append(b);return self._localize(b,text)
    def _entry(self,parent,var,width=140):
        b=ctk.CTkEntry(parent,textvariable=var,width=width,height=28,fg_color=T.BG_SOFT,border_color=T.BORDER,text_color=T.TEXT);self.controls.append(b);return b
    def _panel(self,row):
        f=ctk.CTkFrame(self,fg_color=T.PANEL,border_width=1,border_color=T.BORDER,corner_radius=T.RADIUS_PANEL);f.grid(row=row,column=0,sticky='ew',padx=ui.INSET,pady=(0, ui.GAP_SECTION));f.grid_columnconfigure(0,weight=1);return f
    def _path_row(self,parent,row,key,var,command):
        bar=ctk.CTkFrame(parent,fg_color='transparent');bar.grid(row=row,column=0,sticky='ew',padx=ui.INSET,pady=(ui.GAP_CONTROL if row == 0 else 0, ui.GAP_CONTROL));bar.grid_columnconfigure(1,weight=1)
        self._label(bar,key,width=158,anchor='w').grid(row=0,column=0,sticky='w',padx=(0, ui.GAP_CONTROL))
        entry=self._entry(bar,var);entry.grid(row=0,column=1,sticky='ew',padx=(0, ui.GAP_CONTROL))
        self._button(bar,'choose',command,width=110).grid(row=0,column=2)
        return entry
    def _build(self):
        self.title(f'Wigglinde – {__version__}')
        head=ctk.CTkFrame(self,fg_color='transparent');head.grid(row=0,column=0,sticky='ew',padx=ui.INSET,pady=(ui.INSET, ui.GAP_CONTROL));head.grid_columnconfigure(1,weight=1)
        ctk.CTkLabel(head,text='Wigglinde',font=(T.FONT_FAMILY,26,'bold'),text_color=T.GOLD_LIGHT).grid(row=0,column=0,sticky='w')
        subtitle = ctk.CTkLabel(head, text=self.tr('subtitle'), font=(T.FONT_FAMILY, 14),
                               text_color=T.TEXT_MUTED)
        self._localize(subtitle, 'subtitle').grid(row=0, column=1, sticky='w', padx=ui.INSET, pady=(ui.GAP_CONTROL, 0))
        self._menu(head,self.language,['Deutsch','English'],self._language_changed,96).grid(row=0,column=2)
        f=self._panel(1)
        self.file_entry=self._path_row(f,0,'single',self.input_file,self._choose_file)
        self.folder_entry=self._path_row(f,1,'folder',self.input_folder,self._choose_folder)
        f=self._panel(2);self._check(f,'standard',self.standard,self._dependencies).grid(row=0,column=0,sticky='w',padx=ui.INSET,pady=(ui.GAP_CONTROL, ui.GAP_LABEL))
        own=ctk.CTkFrame(f,fg_color='transparent');own.grid(row=1,column=0,sticky='ew',padx=ui.INSET,pady=(0, ui.GAP_LABEL));own.grid_columnconfigure(1,weight=1)
        self.own_label=self._label(own,'own',width=158,anchor='w');self.own_label.grid(row=0,column=0,padx=(0, ui.GAP_CONTROL))
        self.own_entry=self._entry(own,self.own);self.own_entry.grid(row=0,column=1,sticky='ew',padx=(0, ui.GAP_CONTROL))
        self._button(own,'choose',self._choose_output,width=110).grid(row=0,column=2)
        self.output_label=self._label(f,'',anchor='w',wraplength=740,justify='left');self.output_label.grid(row=2,column=0,sticky='ew',padx=ui.INSET,pady=(0, ui.GAP_CONTROL))
        f=self._panel(3);bar=ctk.CTkFrame(f,fg_color='transparent');bar.grid(row=0,column=0,sticky='ew',padx=ui.INSET,pady=(ui.GAP_CONTROL, ui.GAP_CONTROL));bar.grid_columnconfigure(5,weight=1)
        self._label(bar,'format').grid(row=0,column=0,padx=(0, ui.GAP_CONTROL));self.format_menu=self._menu(bar,self.kind,['MP4','GIF','AVIF',self.tr('png')],self._format_changed,150);self.format_menu.grid(row=0,column=1,padx=(0, ui.GAP_SECTION))
        self._label(bar,'size').grid(row=0,column=2,padx=(0, ui.GAP_CONTROL));self.size_menu=self._menu(bar,self.size,self._sizes(),self._save_quietly,width=100);self.size_menu.grid(row=0,column=3)
        self.unit_label=self._label(bar,self.tr('long_side' if self.kind.get()=='GIF' else 'height'));self.unit_label.grid(row=0,column=4,padx=(ui.GAP_CONTROL, ui.GAP_SECTION))
        self._label(bar,'fps').grid(row=0,column=6,padx=(0, ui.GAP_CONTROL));self.fps_menu=self._menu(bar,self.fps,self._rates(),self._save_quietly,width=80);self.fps_menu.grid(row=0,column=7)
        bar=ctk.CTkFrame(f,fg_color='transparent');bar.grid(row=1,column=0,sticky='ew',padx=ui.INSET,pady=(0, ui.GAP_CONTROL));bar.grid_columnconfigure(2,weight=1)
        self._label(bar,'duration').grid(row=0,column=0,padx=(0, ui.GAP_CONTROL))
        self.duration_entry=self._entry(bar,self.duration,75);self.duration_entry.grid(row=0,column=1)
        self.cycles_label=self._label(bar,'cycles');self.cycles_label.grid(row=0,column=3,padx=(ui.GAP_SECTION, ui.GAP_CONTROL))
        self.cycles_entry=self._entry(bar,self.cycles,75);self.cycles_entry.grid(row=0,column=4)
        for entry in (self.duration_entry,self.cycles_entry):
            entry.bind('<FocusOut>',self._save_quietly);entry.bind('<Return>',self._save_quietly)
        bar=ctk.CTkFrame(f,fg_color='transparent');bar.grid(row=2,column=0,sticky='ew',padx=ui.INSET,pady=(0, ui.GAP_CONTROL));bar.grid_columnconfigure(3,weight=1)
        self._label(bar,'model').grid(row=0,column=0,padx=(0, ui.GAP_CONTROL))
        self.model_menu=self._menu(bar,self.model_name,list(MODELS),self._save_quietly,width=180);self.model_menu.grid(row=0,column=1,sticky='w')
        self._label(bar,'device').grid(row=0,column=2,padx=(ui.INSET, ui.GAP_CONTROL))
        # Reserve the same row for every selection and both languages. Account
        # for the arrow and insets even at the minimum device field width.
        face = self.model_menu._text_label.cget('font')
        widest = max(self.tk.call('font', 'measure', face, label) for label in self.adapters)
        lines = 2 if widest > self.model_menu._apply_widget_scaling(270 - 30 - 10) else 1
        self._menu(bar,self.device,list(self.adapters),width=270,lines=lines).grid(row=0,column=3,sticky='ew')
        self._label(bar,'renderer').grid(row=0,column=4,padx=(ui.INSET, 0))
        self.depth_check=self._check(f,'save_depth',self.save_depth,self._save_quietly)
        self.depth_check.grid(row=3,column=0,sticky='w',padx=ui.INSET,pady=(0, ui.GAP_CONTROL))
        f=self._panel(4);f.grid(sticky='nsew');f.grid_rowconfigure(0,weight=1)
        self.status=self._label(f,'',anchor='w');self.status.grid(row=0,column=0,sticky='ew',padx=ui.INSET,pady=(ui.GAP_CONTROL, 0))
        self.current=self._label(f,self.last_file,anchor='w');self.current.grid(row=1,column=0,sticky='ew',padx=ui.INSET)
        self.progress=ctk.CTkProgressBar(f,fg_color=T.BORDER,progress_color=T.GOLD,height=8);self.progress.grid(row=2,column=0,sticky='ew',padx=ui.INSET,pady=(ui.GAP_LABEL, ui.GAP_LABEL));self.progress.set(0)
        self.elapsed=self._label(f,'',anchor='w');self.elapsed.grid(row=3,column=0,sticky='ew',padx=ui.INSET,pady=(0, ui.GAP_LABEL))
        self._show_status();self._show_elapsed()
        footer=ctk.CTkFrame(self,fg_color='transparent');footer.grid(row=5,column=0,sticky='ew',padx=ui.INSET,pady=(0, ui.INSET));footer.grid_columnconfigure(0,weight=1)
        self.diagnose_button=self._button(footer,'diagnose',lambda:self._start(True),width=220);self.diagnose_button.grid(row=0,column=0,sticky='w',padx=(0, ui.INSET))
        self.start=self._button(footer,'start',self._start,width=150,role='start');self.start.grid(row=0,column=1,padx=(0, ui.GAP_CONTROL))
        self.stop=ui_widgets.CTkButton(footer,role="danger",text=self.tr('cancel'),command=self._cancel,width=120,height=30,state='disabled');self.stop.grid_propagate(False);self.stop.grid(row=0,column=2)

    def _kind(self):return self.kind.get() if self.kind.get() in ('MP4','GIF','AVIF') else 'PNG'
    def _sizes(self):
        if self._kind() == 'GIF':
            return ['512', '640', '800', '1024']
        return [str(height) for height in WIGGLE_HEIGHTS]
    def _rates(self):return ['10','15','20','25'] if self._kind()=='GIF' else ['30','60']
    def _format_changed(self,*_):
        # The menu variable already holds the new format; capture the old one first.
        self._capture_format(self.wiggle_options.format)
        kind=self._kind().lower();self.wiggle_options=replace(self.wiggle_options,format=kind)
        size={'mp4':self.wiggle_options.video_height,'gif':self.wiggle_options.gif_long_side,
              'png':self.wiggle_options.png_height,'avif':self.wiggle_options.avif_height}[kind]
        self.size_menu.configure(values=self._sizes());self.size.set(str(size))
        self.fps_menu.configure(values=self._rates());self.fps.set(str(self.wiggle_options.fps))
        self.unit_label.configure(text=self.tr('long_side' if kind=='gif' else 'height'))
        self._dependencies();self._save_quietly()
    def _language_changed(self,*_):
        kind=self._kind();self.locale='en' if self.language.get()=='English' else 'de'
        for widget,key in self.localized:widget.configure(text=self.tr(key))
        self.format_menu.configure(values=['MP4','GIF','AVIF',self.tr('png')])
        if kind=='PNG':self.kind.set(self.tr('png'))
        self.unit_label.configure(text=self.tr('long_side' if kind=='GIF' else 'height'))
        self.stop.configure(text=self.tr('cancel'))
        self.title(f'Wigglinde – {__version__}')
        self._show_status();self._show_elapsed();self._dependencies();self._save_quietly()
    def _has_input(self):return bool(self.input_file.get().strip() or self.input_folder.get().strip())
    def _input_changed(self,active,other):
        if self.changing_input:return
        self.changing_input=True
        try:
            if active.get().strip():other.set('')
        finally:self.changing_input=False
        self.files=[];self._set_status('ready');self._dependencies()
    def _choose_file(self):
        path=filedialog.askopenfilename(parent=self,title=self.tr('file_dialog'),initialdir=self.settings.get('input_directory',str(Path.home())),filetypes=[(self.tr('images'),'*.jpg *.jpeg *.png *.tif *.tiff *.bmp *.webp *.avif')])
        if path:self.settings['input_directory']=str(Path(path).parent);self.input_file.set(path);self._save_quietly()
    def _choose_folder(self):
        folder=filedialog.askdirectory(parent=self,title=self.tr('folder_dialog'),initialdir=self.settings.get('input_directory',str(Path.home())))
        if folder:self.settings['input_directory']=folder;self.input_folder.set(folder);self._save_quietly()
    def _choose_output(self):
        folder=filedialog.askdirectory(parent=self,title=self.tr('output_dialog'),initialdir=self.own.get() or str(Path.home()))
        if folder:self.own.set(folder);self.standard.set(False);self._dependencies();self._save_quietly()
    def _dependencies(self):
        if self.running:return
        mp4=self._kind()=='MP4'
        self.cycles_entry.configure(state='normal' if mp4 else 'disabled',text_color=T.TEXT if mp4 else T.TEXT_DISABLED)
        self.cycles_label.configure(text_color=T.TEXT if mp4 else T.TEXT_DISABLED)
        own=not self.standard.get();self.own_entry.configure(state='normal' if own else 'disabled',text_color=T.TEXT if own else T.TEXT_DISABLED);self.own_label.configure(text_color=T.TEXT if own else T.TEXT_DISABLED)
        self.start.configure(state='normal' if self._has_input() else 'disabled')
        self.diagnose_button.configure(state='normal' if self.input_file.get().strip() else 'disabled')
        if own:target=self.own.get() or self.tr('choose_output')
        elif self.input_folder.get().strip():target=str(Path(self.input_folder.get().strip())/'output')
        elif self.input_file.get().strip():target=str(Path(self.input_file.get().strip()).parent/'output')
        else:target=self.tr('after_input')
        self.output_label.configure(text=self.tr('target',path=target))
    def _capture_format(self,kind):
        size_key={'mp4':'video_height','gif':'gif_long_side','png':'png_height','avif':'avif_height'}[kind]
        fps_key='video_fps' if kind=='mp4' else kind+'_fps'
        self.wiggle_options=replace(self.wiggle_options,**{size_key:int(self.size.get()),fps_key:int(self.fps.get())})
    def _wiggle_options(self):
        kind=self._kind().lower()
        try:
            self._capture_format(kind)
            duration=float(self.duration.get().replace(',','.'))
        except ValueError:raise ValueError(self.tr('numbers')) from None
        try:
            cycles=int(self.cycles.get())
        except ValueError:
            if kind=='mp4':raise ValueError(self.tr('numbers')) from None
            cycles=self.wiggle_options.video_cycles
        if kind!='mp4' and cycles<1:
            cycles=self.wiggle_options.video_cycles
        return replace(self.wiggle_options,format=kind,cycle_seconds=duration,
                       video_cycles=cycles,save_depth=self.save_depth.get())
    def _save(self):
        self.settings.update(standard_output=self.standard.get(),own_output=self.own.get(),language=self.locale,device_id=self.adapters[self.device.get()],save_depth=self.save_depth.get(),
            last_input_file=self.input_file.get(),last_input_folder=self.input_folder.get(),model=self.model_name.get())
        # A partly typed invalid number must not discard the last valid options.
        try:
            options=self._wiggle_options();options.validate();self.wiggle_options=options;self.settings['wiggle']=options.to_settings()
        except ValueError:pass
        temporary=self.settings_path.with_name(self.settings_path.name+'.partial')
        temporary.write_text(json.dumps(self.settings,ensure_ascii=False,indent=2),encoding='utf-8')
        temporary.replace(self.settings_path)
    def _save_quietly(self,*_):
        try:self._save()
        except OSError:pass
    def _collect_input(self):
        file=self.input_file.get().strip();folder=self.input_folder.get().strip()
        if file:
            path=Path(file)
            if not path.is_file() or path.suffix.lower() not in EXTENSIONS:raise ValueError(self.tr('bad_file'))
            return [path.resolve()],None
        if folder:
            root=Path(folder).resolve()
            if not root.is_dir():raise ValueError(self.tr('bad_folder'))
            excluded=[root/'output',self.app_dir/'_temp']
            if self.own.get():excluded.append(Path(self.own.get()))
            files=collect_files(root,excluded)
            if not files:raise ValueError(self.tr('empty'))
            return files,root
        raise ValueError(self.tr('choose_input'))
    def _start(self,depth_only=False):
        if self.running or not self._has_input():return
        if depth_only and not self.input_file.get().strip():return
        try:
            options=self._wiggle_options();options.validate()
            if not depth_only and not self.standard.get() and not self.own.get().strip():raise ValueError(self.tr('choose_output'))
            self.files,self.source_root=self._collect_input();self._save()
        except (ValueError,OSError) as e:messagebox.showerror('Wigglinde',message(self.locale,str(e)),parent=self);return
        self.running=True;self.cancel_event.clear();self.started=time.monotonic();self.progress.set(0)
        self.diagnosing=depth_only;self.error_count=0;self.last_file='';self.current.configure(text='');self.elapsed_seconds=0;self._show_elapsed()
        self._set_busy(True);self._set_status('starting')
        threading.Thread(target=self._work,args=(list(self.files),self.source_root,self.standard.get(),Path(self.own.get()),options,self.adapters[self.device.get()],self.device.get(),depth_only,self.model_name.get()),daemon=True).start()
    def _set_busy(self,busy):
        self.cycles_label.configure(text_color=T.TEXT_DISABLED if busy or self._kind()!='MP4' else T.TEXT)
        for control in self.controls:
            control.configure(state='disabled' if busy else 'normal')
            if isinstance(control,ctk.CTkEntry):control.configure(text_color=T.TEXT_DISABLED if busy else T.TEXT)
            if isinstance(control,ctk.CTkCheckBox):control.configure(fg_color=T.CHECKBOX_DISABLED if busy else T.GOLD,hover_color=T.CHECKBOX_DISABLED if busy else T.GOLD_LIGHT)
        self.stop.configure(state='normal' if busy else 'disabled')
        if not busy:self._dependencies()
    def _set_status(self,key,**values):self.status_value=(key,values);self._show_status()
    def _show_status(self):
        key,values=self.status_value
        text=message(self.locale,values['text']) if key=='pipeline' else self.tr(key,**values)
        if key in ('finished','cancelled') and self.error_count:text+=self.tr('errors',count=self.error_count)
        self.status.configure(text=text)
    def _show_elapsed(self):
        self.elapsed.configure(text='' if self.elapsed_seconds is None else self.tr('elapsed',minutes=self.elapsed_seconds//60,seconds=self.elapsed_seconds%60))
    def _work(self,files,root,standard,own,options,device_id,device_name,depth_only=False,model_name=DEFAULT_MODEL):
        completed=0;errors=[];cancelled=False;diagnosis=None
        try:
            self.processor=BatchProcess(app_dir=self.app_dir,files=files,root=root,standard=standard,own=own,options=options,
                device_id=device_id,device_name=device_name,depth_only=depth_only,model_name=model_name)
            if self.cancel_event.is_set():self.processor.cancel()
            self.processor.start()
            for kind,payload in self.processor.messages():
                if kind!='done':self.events.put((kind,payload));continue
                completed,failures,cancelled,diagnosis=payload
                for failure in failures:
                    details=failure['detail']
                    if failure['memory']:details=self.tr('memory')+'\n'+details
                    prefix=failure['file']+': ' if failure['file'] else ''
                    errors.append(prefix+self._error_message(details[:1800]))
        except Exception as e:errors.append(self._error_message(error_message(e)))
        finally:
            if self.processor:
                try:self.processor.close()
                except Exception as e:errors.append(self._error_message(error_message(e)))
            self.processor=None;self.events.put(('done',(completed,errors,cancelled,diagnosis)))
    def _error_message(self,text):
        if text.startswith('GPU_INIT: '):return self.tr('gpu_failed',error=text[10:])
        if text.startswith('WORKER_EXIT: '):return self.tr('worker_failed',code=text[13:])
        return message(self.locale,text)
    def _cancel(self):
        self.cancel_event.set();self.stop.configure(state='disabled');self._set_status('cancelling')
        if self.processor:self.processor.cancel()
    def _play_ready_sound(self):
        path=self.app_dir/'assets/ready.wav'
        if not path.is_file():return
        try:
            if sys.platform=='win32':
                import winsound
                winsound.PlaySound(str(path),winsound.SND_FILENAME|winsound.SND_ASYNC|winsound.SND_NODEFAULT)
            else:
                import shutil,subprocess
                player=shutil.which('afplay') if sys.platform=='darwin' else (shutil.which('paplay') or shutil.which('aplay'))
                if player:subprocess.Popen([player,str(path)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        except OSError:pass
    def _poll(self):
        try:
            while True:
                kind,payload=self.events.get_nowait()
                if kind=='file':self.last_file=payload[:105];self.current.configure(text=self.last_file)
                elif kind=='progress' and not self.cancel_event.is_set():
                    if self.status_value != ('pipeline', {'text': payload[0]}):
                        self._set_status('pipeline',text=payload[0])
                    self.progress.set(payload[1])
                elif kind=='done':
                    completed,errors,cancelled,diagnosis=payload;self.running=False;self.error_count=len(errors);self._set_busy(False)
                    self._set_status('cancelled' if cancelled else 'diagnosed' if diagnosis else 'finished',count=completed)
                    if not cancelled:self.progress.set(1)
                    if completed and not cancelled and not self.diagnosing:self._play_ready_sound()
                    if errors:messagebox.showerror('Wigglinde','\n\n'.join(errors[:4])+'\n\n'+self.tr('details'),parent=self)
                    elif diagnosis:
                        peaks=[s['peak'] for s in diagnosis['memory']['stages'].values()]
                        def peak(name):
                            values=[p[name] for p in peaks if name in p]
                            return f'{max(values)/1024**2:.0f} MiB' if values else '—'
                        messagebox.showinfo('Wigglinde',self.tr('diagnosis_result',size=' × '.join(map(str,diagnosis['processing_size'])),
                            model=diagnosis['model'],device=diagnosis['device'],depth=f"{diagnosis['depth_seconds']:.2f}",
                            load=f"{diagnosis['stage_seconds'].get('model_load',0):.2f}",
                            ram=peak('main_rss_bytes'),gpu=peak('gpu_process_local_usage_bytes')),parent=self)
        except queue.Empty:pass
        if self.running:
            elapsed = int(time.monotonic()-self.started)
            if elapsed != self.elapsed_seconds:
                self.elapsed_seconds = elapsed
                self._show_elapsed()
        self.after(100,self._poll)
    def _close(self):
        if self.running:self._cancel();self.after(150,self._close);return
        self._save_quietly();self.destroy()

def main():
    root=app_directory()
    if len(sys.argv)>1 and sys.argv[1]=='--self-test':
        from .smoke import run
        run(root,Path(sys.argv[2]));return
    WigglindeApp(root).mainloop()
