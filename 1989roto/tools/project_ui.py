"""The desktop editor. Native file choosers; no server, network, Android SDK or account required."""
import tkinter as tk
from tkinter import filedialog as fd, messagebox as msg, ttk
from pathlib import Path
import projects

class Editor:
    def __init__(self,root):
        self.root=root;self.current=None;self.dirty=False;self.vars={};self.view=ttk.Frame(root,padding=18);self.view.pack(fill='both',expand=True);self.view.columnconfigure(1,weight=1)
        root.title('1989  /  ROTO Mod Compiler');root.minsize(640,520)
        bar=ttk.Frame(self.view);bar.grid(row=0,column=0,columnspan=3,sticky='ew',pady=(0,10));ttk.Label(bar,text='1989   /   MOD PROJECT',font=('TkDefaultFont',15,'bold')).pack(side='left');
        for text,fn in [('Save project',self.save),('Open project',self.open),('Create new project',self.reset)]:ttk.Button(bar,text=text,command=fn).pack(side='right',padx=2)
        self.help=ttk.Label(self.view,text='Make a .roto here. Sign and install your own game copy in 1989 on Android.');self.help.grid(row=1,column=0,columnspan=3,sticky='w',pady=(0,10))
        fields=[('Mod folder','modFolder','Choose folder',self.folder),('APK name','apkName',None,None),('App name (optional)','appName',None,None),('Bundle ID','bundleId',None,None),('App icon','iconFile','Choose image',self.icon),('Mod ID','modId',None,None),('Creator','creator',None,None),('Version','version',None,None),('Menu subtitle','subtitle',None,None)]
        for row,(name,key,action,fn) in enumerate(fields,2):
            ttk.Label(self.view,text=name).grid(row=row,column=0,sticky='w',padx=(0,12),pady=4);var=self.vars[key]=tk.StringVar();ent=ttk.Entry(self.view,textvariable=var);ent.grid(row=row,column=1,columnspan=1 if action else 2,sticky='ew',pady=4)
            if action:
                if key=='modFolder':ent.state(['readonly'])
                ttk.Button(self.view,text=action,command=fn).grid(row=row,column=2,sticky='ew',padx=(8,0))
        self.vars['addWake']=tk.BooleanVar();ttk.Checkbutton(self.view,text='Speed up every player wake-up animation (10×)',variable=self.vars['addWake']).grid(row=11,column=1,columnspan=2,sticky='w',pady=5)
        ttk.Label(self.view,wraplength=610,text='Leave App name and App icon blank to use Granny: Legacy and its original icon. A custom name or icon can be set independently. Mod ID identifies the pack; Bundle ID identifies the separate game.').grid(row=12,column=0,columnspan=3,sticky='w',pady=(4,10))
        ttk.Separator(self.view).grid(row=13,column=0,columnspan=3,sticky='ew');self.status=tk.StringVar();ttk.Label(self.view,textvariable=self.status,wraplength=530).grid(row=14,column=0,columnspan=3,sticky='w',pady=6)
        self.build_button=ttk.Button(self.view,text='Build .roto Mod File!',command=self.build);self.build_button.grid(row=15,column=0,columnspan=3,sticky='ew',ipady=5)
        for var in self.vars.values():var.trace_add('write',self.changed)
        self.assign(projects.new(),None);root.protocol('WM_DELETE_WINDOW',self.quit)
    def changed(self,*_):self.dirty=True
    def values(self):return dict(schema=1,**{k:v.get() for k,v in self.vars.items()})
    def assign(self,obj,path):
        for k,v in self.vars.items():v.set(obj[k])
        self.current=path;self.dirty=False;self.status.set('Project: '+(str(path) if path else 'Untitled • Choose a mod folder to begin.'))
    def discard(self):return not self.dirty or msg.askyesno('Discard unsaved settings?','Continue without saving changes to this project?',parent=self.root)
    def quit(self):
        if self.discard():self.root.destroy()
    def reset(self):
        if self.discard():self.assign(projects.new(),None)
    def fail(self,e):msg.showerror('1989  /  Could not finish',str(e),parent=self.root)
    def folder(self):
        f=fd.askdirectory(parent=self.root,title='Choose an empty mod folder, or a source folder with overlay/')
        if not f:return
        try:
            vals=projects.seed(f)
            for k,v in vals.items():self.vars[k].set(v)
            self.status.set('Mod folder loaded. Review the settings below before building.')
        except Exception as e:self.fail(e)
    def icon(self):
        f=fd.askopenfilename(parent=self.root,title='Choose a local app icon',filetypes=[('Images','*.png *.jpg *.jpeg *.webp')]);
        if f:self.vars['iconFile'].set(f)
    def save(self):
        dest=self.current or fd.asksaveasfilename(parent=self.root,title='Save project settings outside the mod folder',defaultextension='.1989project',filetypes=[('1989 project','*.1989project')]);
        if not dest:return
        try:projects.save(self.values(),dest);self.assign(self.values(),dest);self.status.set('Saved project: '+str(dest))
        except Exception as e:self.fail(e)
    def open(self):
        if not self.discard():return
        f=fd.askopenfilename(parent=self.root,title='Open a saved project',filetypes=[('1989 project','*.1989project')]);
        if not f:return
        try:self.assign(projects.load(f),f)
        except Exception as e:self.fail(e)
    def build(self):
        try:
            p=self.values();projects.validate(p)
            if not p['modFolder']:raise ValueError('Choose a mod folder before building.')
            f=fd.asksaveasfilename(parent=self.root,title='Build a NEW .roto outside the mod folder',defaultextension='.roto',initialdir=Path(p['modFolder']).parent,initialfile=Path(p['apkName']).stem+'.roto',filetypes=[('1989 ROTO mod','*.roto')]);
            if not f:return
            n=projects.build(p,f);self.status.set(f'Built {n} setting file(s): {f}');msg.showinfo('Mod file ready',f'{Path(f).name}\n\nOn Android: Add mod → Choose .roto files → Sign Granny. Confirm the Android installation prompt.',parent=self.root)
        except Exception as e:self.fail(e)

def open_window():
    root=tk.Tk();Editor(root);root.mainloop()
